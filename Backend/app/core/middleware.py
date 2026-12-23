import logging
import time
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Message

from app.core.errors import current_request_id, error_payload
from app.core.logging import request_id_ctx
from app.core.text import mask_sensitive_path

REQUEST_ID_HEADER = "X-Request-ID"
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    ),
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

logger = logging.getLogger("prebook.request")


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid4())
        request.state.request_id = request_id
        token = request_id_ctx.set(request_id)
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, hsts_seconds: int) -> None:
        super().__init__(app)
        self._hsts_seconds = hsts_seconds

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if self._hsts_seconds > 0 and request.url.scheme == "https":
            response.headers.setdefault(
                "Strict-Transport-Security",
                f"max-age={self._hsts_seconds}; includeSubDomains; preload",
            )
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, max_bytes: int) -> None:
        super().__init__(app)
        self._max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        content_length = request.headers.get("content-length")
        if content_length is None:
            if request.method in {"POST", "PUT", "PATCH"}:
                return self._length_required(request)
        else:
            try:
                declared = int(content_length)
            except ValueError:
                return self._too_large(request)
            if declared > self._max_bytes:
                return self._too_large(request)
        receive = request.receive
        consumed = 0

        async def limited_receive() -> Message:
            nonlocal consumed
            message = await receive()
            if message["type"] == "http.request":
                consumed += len(message.get("body", b""))
                if consumed > self._max_bytes:
                    raise _RequestBodyTooLarge
            return message

        request._receive = limited_receive
        try:
            return await call_next(request)
        except _RequestBodyTooLarge:
            return self._too_large(request)

    def _length_required(self, request: Request) -> JSONResponse:
        return JSONResponse(
            status_code=411,
            content=error_payload(
                "length_required",
                "L'en-tête Content-Length est obligatoire pour cette requête.",
                current_request_id(request),
            ),
        )

    def _too_large(self, request: Request) -> JSONResponse:
        return JSONResponse(
            status_code=413,
            content=error_payload(
                "request_too_large",
                "La requête dépasse la taille maximale autorisée.",
                current_request_id(request),
            ),
        )


class _RequestBodyTooLarge(Exception):
    pass


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        started_at = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            logger.exception(
                "request_failed",
                extra={
                    "extra_fields": {
                        "method": request.method,
                        "path": mask_sensitive_path(request.url.path),
                        "duration_ms": duration_ms,
                    }
                },
            )
            raise
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        logger.info(
            "request_completed",
            extra={
                "extra_fields": {
                    "method": request.method,
                    "path": mask_sensitive_path(request.url.path),
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response
