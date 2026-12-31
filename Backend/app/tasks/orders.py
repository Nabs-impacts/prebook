import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID

from arq import Retry

from app.core.config import get_settings
from app.db.session import get_redis_client, get_session_factory
from app.repositories.admin import AdminRepository
from app.repositories.catalog_cache import CatalogCacheRepository
from app.repositories.download import DownloadRepository
from app.repositories.ebook import EbookRepository
from app.repositories.order import OrderRepository
from app.repositories.order_rate_limit import OrderRateLimitRepository
from app.repositories.payment_state import PaymentStateRepository
from app.repositories.settings import SettingsRepository
from app.services.delivery import DeliveryTokenService
from app.services.email import get_email_sender
from app.services.fulfillment import FulfillmentService
from app.services.order import OrderService
from app.services.payment_provider import get_payment_registry
from app.services.settings import SettingsService
from app.services.storage import get_storage_backend
from app.services.watermark import WatermarkService
from app.tasks.queue import FULFILLMENT_MAX_TRIES, ArqTaskQueue

logger = logging.getLogger("prebook.tasks")


@asynccontextmanager
async def order_service() -> AsyncIterator[OrderService]:
    settings = get_settings()
    redis = get_redis_client()
    async with get_session_factory()() as session:
        settings_service = SettingsService(
            SettingsRepository(session, redis),
            AdminRepository(session),
        )
        yield OrderService(
            OrderRepository(session),
            EbookRepository(session),
            settings_service,
            get_payment_registry(),
            OrderRateLimitRepository(redis),
            CatalogCacheRepository(redis),
            ArqTaskQueue(),
            AdminRepository(session),
            PaymentStateRepository(redis),
            provider_code=settings.PAYMENT_PROVIDER,
            rate_limit_attempts=settings.ORDER_RATE_LIMIT_ATTEMPTS,
            rate_limit_window_seconds=settings.ORDER_RATE_LIMIT_WINDOW_SECONDS,
            reconciliation_max_age_minutes=settings.ORDER_RECONCILIATION_MAX_AGE_MINUTES,
            reconciliation_interval_minutes=settings.ORDER_RECONCILIATION_INTERVAL_MINUTES,
            reconciliation_max_interval_minutes=settings.ORDER_RECONCILIATION_MAX_INTERVAL_MINUTES,
            task_batch_size=settings.ORDER_TASK_BATCH_SIZE,
            webhook_rate_limit_attempts=settings.MONEYFUSION_WEBHOOK_RATE_LIMIT_ATTEMPTS,
            webhook_rate_limit_window_seconds=settings.MONEYFUSION_WEBHOOK_RATE_LIMIT_WINDOW_SECONDS,
        )


@asynccontextmanager
async def fulfillment_service() -> AsyncIterator[FulfillmentService]:
    settings = get_settings()
    async with get_session_factory()() as session:
        download_repository = DownloadRepository(session)
        token_service = DeliveryTokenService(
            download_repository,
            get_email_sender(),
            token_ttl_days=settings.DOWNLOAD_TOKEN_TTL_DAYS,
            max_downloads=settings.DOWNLOAD_MAX_DOWNLOADS,
            base_url=settings.download_base_url,
        )
        yield FulfillmentService(
            download_repository,
            AdminRepository(session),
            get_storage_backend(),
            WatermarkService(settings.WATERMARK_MAX_SOURCE_BYTES),
            token_service,
        )


def fulfillment_backoff_seconds(job_try: int) -> int:
    delay: int = 2 ** max(job_try, 1)
    return min(delay, 300)


async def fulfill_order(ctx: dict[str, Any], order_id: str) -> None:
    parsed_id = UUID(order_id)
    job_try = int(ctx.get("job_try", 1))
    try:
        async with fulfillment_service() as service:
            await service.fulfill(parsed_id)
    except Exception as error:
        logger.warning(
            "fulfill_order_attempt_failed",
            extra={
                "extra_fields": {
                    "order_id": str(parsed_id),
                    "job_try": job_try,
                    "error": type(error).__name__,
                }
            },
        )
        if job_try >= FULFILLMENT_MAX_TRIES:
            async with fulfillment_service() as service:
                await service.mark_failed(
                    parsed_id,
                    f"{type(error).__name__}: {error}",
                )
            return
        raise Retry(defer=fulfillment_backoff_seconds(job_try)) from error


async def reconcile_payment_orders(ctx: dict[str, Any]) -> int:
    async with order_service() as service:
        return await service.reconcile_payment_orders()
