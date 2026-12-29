from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.maintenance import MaintenanceMiddleware
from app.core.middleware import (
    RequestIDMiddleware,
    RequestLoggingMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.core.observability import init_sentry
from app.db.session import close_redis, dispose_engine
from app.services.settings import load_maintenance_settings
from app.services.storage import get_storage_backend


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    init_sentry(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await close_redis()
        await dispose_engine()

    docs_enabled = settings.docs_enabled
    app = FastAPI(
        title=settings.APP_NAME,
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    app.state.maintenance_settings_provider = load_maintenance_settings
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(MaintenanceMiddleware)
    app.add_middleware(
        SecurityHeadersMiddleware,
        hsts_seconds=settings.SECURITY_HSTS_SECONDS if settings.is_production else 0,
    )
    app.add_middleware(RequestSizeLimitMiddleware, max_bytes=settings.REQUEST_MAX_BYTES)
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "ETag"],
        max_age=600,
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")
    get_storage_backend()
    if settings.STORAGE_BACKEND == "local":
        app.mount(
            settings.STORAGE_PUBLIC_URL,
            StaticFiles(directory=settings.storage_public_dir),
            name="media",
        )
    return app


app = create_app()
