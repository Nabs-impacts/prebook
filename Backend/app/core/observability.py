import logging
from typing import Any

import sentry_sdk
from sentry_sdk.types import Event, Hint

from app.core.config import Settings
from app.core.text import mask_email

SENSITIVE_KEYS = {
    "authorization",
    "cookie",
    "set-cookie",
    "password",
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
}

logger = logging.getLogger("prebook.observability")


def _scrub_mapping(value: dict[Any, Any]) -> dict[Any, Any]:
    cleaned: dict[Any, Any] = {}
    for key, item in value.items():
        normalized = str(key).lower()
        if normalized in SENSITIVE_KEYS:
            cleaned[key] = "[Filtered]"
        elif normalized == "url" and isinstance(item, str):
            cleaned[key] = item.split("?", 1)[0]
        elif isinstance(item, dict):
            cleaned[key] = _scrub_mapping(item)
        elif isinstance(item, list):
            cleaned[key] = [_scrub_value(entry) for entry in item]
        else:
            cleaned[key] = _scrub_value(item)
    return cleaned


def _scrub_value(value: Any) -> Any:
    if isinstance(value, dict):
        return _scrub_mapping(value)
    if isinstance(value, list):
        return [_scrub_value(entry) for entry in value]
    if isinstance(value, str) and "@" in value and "." in value:
        return mask_email(value)
    return value


def scrub_event(event: Event, hint: Hint) -> Event | None:
    request = event.get("request")
    if isinstance(request, dict):
        event["request"] = _scrub_mapping(request)
    extra = event.get("extra")
    if isinstance(extra, dict):
        event["extra"] = _scrub_mapping(extra)
    contexts = event.get("contexts")
    if isinstance(contexts, dict):
        event["contexts"] = _scrub_mapping(contexts)
    breadcrumbs = event.get("breadcrumbs")
    if isinstance(breadcrumbs, dict):
        event["breadcrumbs"] = _scrub_mapping(breadcrumbs)
    event.pop("user", None)
    return event


def init_sentry(settings: Settings) -> None:
    if not settings.SENTRY_DSN:
        return
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.ENV,
        traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
        send_default_pii=False,
        before_send=scrub_event,
    )
    logger.info("sentry_initialized", extra={"extra_fields": {"environment": settings.ENV}})
