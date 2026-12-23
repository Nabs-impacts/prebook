import logging
from typing import Any, cast

import pytest
from app.core.config import Settings
from app.core.errors import BadRequestError
from app.core.logging import JsonFormatter, SensitiveDataFilter
from app.services.video_provider import ExternalUrlProvider
from fastapi import FastAPI
from fastapi.routing import APIRoute
from httpx import AsyncClient
from pydantic import ValidationError

VALID_SECRET = "9fK2mQ7sV4xR1pL8nB6tY3cW5hJ0dG2aE"


def production_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "_env_file": None,
        "ENV": "production",
        "DEBUG": False,
        "SECRET_KEY": VALID_SECRET,
        "DATABASE_URL": "postgresql+asyncpg://user:pass@localhost:5432/db",
        "REDIS_URL": "redis://localhost:6379/0",
        "CORS_ORIGINS": ["https://prebook.example"],
        "FRONTEND_BASE_URL": "https://prebook.example",
        "PAYMENT_FAKE_ENABLED": False,
        "MONEYFUSION_API_URL": "https://moneyfusion.example/api",
        "MONEYFUSION_WEBHOOK_PATH_SECRET": "webhook-secret",
        "API_PUBLIC_BASE_URL": "https://api.prebook.example",
        "IPAY_SECRET_KEY": "ipay-secret",
        "IPAY_WEBHOOK_SECRET": "ipay-webhook",
        "SMTP_HOST": "smtp.example.com",
        "SMTP_USERNAME": "smtp-user",
        "SMTP_PASSWORD": "smtp-password",
        "STORAGE_BACKEND": "local",
    }
    values.update(overrides)
    return Settings(**values)


def test_valid_production_settings_disable_docs() -> None:
    settings = production_settings()

    assert settings.docs_enabled is False
    assert settings.is_production is True


def test_production_rejects_weak_secret() -> None:
    with pytest.raises(ValidationError):
        production_settings(SECRET_KEY="test-secret-key-with-at-least-32-characters")


def test_production_rejects_debug() -> None:
    with pytest.raises(ValidationError):
        production_settings(DEBUG=True)


def test_production_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError):
        production_settings(CORS_ORIGINS=["*"])


def test_production_rejects_missing_payment_secret() -> None:
    with pytest.raises(ValidationError):
        production_settings(MONEYFUSION_API_URL=None)
    with pytest.raises(ValidationError):
        production_settings(PAYMENT_PROVIDER="ipay_money", IPAY_SECRET_KEY=None)


def test_production_rejects_missing_smtp_secret() -> None:
    with pytest.raises(ValidationError):
        production_settings(SMTP_PASSWORD=None)


def test_production_rejects_missing_r2_secret() -> None:
    with pytest.raises(ValidationError):
        production_settings(STORAGE_BACKEND="r2")


def test_production_accepts_complete_r2_configuration() -> None:
    settings = production_settings(
        STORAGE_BACKEND="r2",
        R2_ACCOUNT_ID="account",
        R2_ACCESS_KEY_ID="access",
        R2_SECRET_ACCESS_KEY="secret",
        R2_BUCKET="bucket",
        R2_PUBLIC_BASE_URL="https://cdn.example.com",
    )

    assert settings.STORAGE_BACKEND == "r2"


async def test_security_headers_are_added(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


async def test_request_size_limit_rejects_large_requests(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/track/pageview",
        content=b"",
        headers={"Content-Length": str(10**9)},
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_too_large"


def dependency_names(dependant: Any) -> set[str]:
    names = {getattr(dependant.call, "__name__", "")}
    for child in dependant.dependencies:
        names.update(dependency_names(child))
    return names


def collect_api_routes(routes: Any) -> list[APIRoute]:
    collected: list[APIRoute] = []
    for route in routes:
        if isinstance(route, APIRoute):
            collected.append(route)
        nested = getattr(route, "routes", None)
        if nested:
            collected.extend(collect_api_routes(nested))
        original = getattr(route, "original_router", None)
        if original is not None and original is not route:
            collected.extend(collect_api_routes(original.routes))
    return collected


def test_every_admin_route_requires_admin_guard(app: FastAPI) -> None:
    checked = 0
    for route in collect_api_routes(app.routes):
        if not route.path.startswith("/admin"):
            continue
        names = dependency_names(route.dependant)
        assert {"require_admin", "require_super_admin"} & names, route.path
        checked += 1
    assert checked > 0


def test_sensitive_data_filter_masks_emails_tokens_and_references() -> None:
    record = logging.LogRecord(
        name="prebook.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Login admin@prebook.io with Bearer abcdefghijklmnopqrstuvwxyz012345",
        args=(),
        exc_info=None,
    )
    cast(Any, record).extra_fields = {
        "email": "buyer@example.com",
        "reference": "ipay-reference-full",
        "order_id": "6f7a4c6e-1b3f-4f5a-9d67-2c8f2e4b1a90",
    }

    SensitiveDataFilter().filter(record)
    payload = JsonFormatter().format(record)

    assert "admin@prebook.io" not in payload
    assert "buyer@example.com" not in payload
    assert "ipay-reference-full" not in payload
    assert "abcdefghijklmnopqrstuvwxyz012345" not in payload
    extra_fields = cast(dict[str, Any], cast(Any, record).extra_fields)
    assert extra_fields["reference"] == "[Filtered]"
    assert extra_fields["order_id"] == "6f7a4c6e-1b3f-4f5a-9d67-2c8f2e4b1a90"


@pytest.mark.parametrize(
    "url",
    [
        "http://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://127.0.0.1/video",
        "https://10.0.0.5/video",
        "https://192.168.1.10/video",
        "https://user:pass@www.youtube.com/watch?v=dQw4w9WgXcQ",
    ],
)
def test_external_video_url_rejects_unsafe_targets(url: str) -> None:
    with pytest.raises(BadRequestError):
        ExternalUrlProvider().parse(url)


def test_external_video_url_accepts_https_youtube() -> None:
    parsed = ExternalUrlProvider().parse("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    assert parsed.provider_video_id == "dQw4w9WgXcQ"
