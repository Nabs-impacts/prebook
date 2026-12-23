import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from app.core.text import mask_email

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BEARER_PATTERN = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")
SECRET_PATTERN = re.compile(r"(?i)((?:secret|token|password|reference)[\"']?\s*[:=]\s*)[^\s,}]+")
SENSITIVE_KEYS = {
    "authorization",
    "cookie",
    "set-cookie",
    "password",
    "password_hash",
    "secret",
    "secret_key",
    "secret-hash",
    "token",
    "access_token",
    "refresh_token",
    "download_token",
    "api_key",
    "reference",
    "provider_reference",
    "transaction_reference",
    "email",
    "buyer_email",
    "phone",
    "buyer_phone",
    "numerosend",
    "msisdn",
}


def sanitize_text(value: str) -> str:
    cleaned = BEARER_PATTERN.sub(r"\1[Filtered]", value)
    cleaned = SECRET_PATTERN.sub(r"\1[Filtered]", cleaned)
    return EMAIL_PATTERN.sub(lambda match: mask_email(match.group(0)), cleaned)


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, dict):
        return _sanitize_mapping(value)
    if isinstance(value, (list, tuple)):
        return [_sanitize_value(entry) for entry in value]
    return value


def _sanitize_mapping(value: dict[Any, Any]) -> dict[Any, Any]:
    cleaned: dict[Any, Any] = {}
    for key, item in value.items():
        if str(key).lower() in SENSITIVE_KEYS and item is not None:
            cleaned[key] = "[Filtered]"
        else:
            cleaned[key] = _sanitize_value(item)
    return cleaned


class SensitiveDataFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = sanitize_text(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(_sanitize_value(arg) for arg in record.args)
        elif isinstance(record.args, dict):
            record.args = _sanitize_mapping(record.args)
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            record.extra_fields = _sanitize_mapping(extra_fields)
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_ctx.get(),
            "module": record.module,
            "function": record.funcName,
        }
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            payload.update(extra_fields)
        if record.exc_info:
            payload["exception"] = sanitize_text(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(SensitiveDataFilter())
    root = logging.getLogger()
    root.handlers.clear()
    root.filters.clear()
    root.setLevel(level)
    root.addFilter(SensitiveDataFilter())
    root.addHandler(handler)
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access", "arq"):
        logger = logging.getLogger(logger_name)
        logger.handlers.clear()
        logger.propagate = True
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
