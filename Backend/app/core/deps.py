from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import UnauthorizedError
from app.db.session import get_redis_client, get_session
from app.models.user import User
from app.repositories.admin import AdminRepository
from app.repositories.catalog_cache import CatalogCacheRepository
from app.repositories.coupon import CouponRepository
from app.repositories.coupon_rate_limit import CouponRateLimitRepository
from app.repositories.download import DownloadRepository
from app.repositories.download_rate_limit import DownloadRateLimitRepository
from app.repositories.ebook import EbookRepository
from app.repositories.health import HealthRepository
from app.repositories.login_attempt import LoginAttemptRepository
from app.repositories.order import OrderRepository
from app.repositories.order_rate_limit import OrderRateLimitRepository
from app.repositories.payment_state import PaymentStateRepository
from app.repositories.review import ReviewRepository
from app.repositories.review_rate_limit import ReviewRateLimitRepository
from app.repositories.settings import SettingsRepository
from app.repositories.stats import StatsRepository
from app.repositories.stats_cache import StatsCacheRepository
from app.repositories.token import TokenRepository
from app.repositories.tracking import TrackingRepository
from app.repositories.video import VideoRepository
from app.services.admin import AdminService
from app.services.auth import AuthService, ensure_admin, ensure_super_admin
from app.services.coupon import CouponService
from app.services.delivery import DeliveryTokenService
from app.services.download import DownloadService
from app.services.ebook import EbookService
from app.services.email import EmailSender
from app.services.email import get_email_sender as build_email_sender
from app.services.fulfillment import FulfillmentService
from app.services.health import HealthService
from app.services.order import OrderService
from app.services.payment_provider import PaymentProviderRegistry, get_payment_registry
from app.services.settings import SettingsService
from app.services.stats import StatsService
from app.services.stats_aggregation import StatsAggregationService
from app.services.storage import StorageBackend, get_storage_backend
from app.services.tracking import TrackingService
from app.services.video import VideoService
from app.services.video_provider import CloudflareStreamProvider, ExternalUrlProvider
from app.services.watermark import WatermarkService
from app.tasks.queue import ArqTaskQueue, TaskQueue

DbSession = Annotated[AsyncSession, Depends(get_session)]
RedisClient = Annotated[Redis, Depends(get_redis_client)]

bearer_scheme = HTTPBearer(auto_error=False)


def get_health_service(session: DbSession, redis: RedisClient) -> HealthService:
    return HealthService(HealthRepository(session, redis))


def get_admin_repository(session: DbSession) -> AdminRepository:
    return AdminRepository(session)


def get_token_repository(redis: RedisClient) -> TokenRepository:
    return TokenRepository(redis)


def get_login_attempt_repository(redis: RedisClient) -> LoginAttemptRepository:
    return LoginAttemptRepository(redis)


def get_auth_service(
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
    token_repository: Annotated[TokenRepository, Depends(get_token_repository)],
    login_attempt_repository: Annotated[
        LoginAttemptRepository, Depends(get_login_attempt_repository)
    ],
) -> AuthService:
    return AuthService(admin_repository, token_repository, login_attempt_repository)


def get_admin_service(
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
    token_repository: Annotated[TokenRepository, Depends(get_token_repository)],
) -> AdminService:
    return AdminService(admin_repository, token_repository)


def get_settings_repository(session: DbSession, redis: RedisClient) -> SettingsRepository:
    return SettingsRepository(session, redis)


def get_settings_service(
    settings_repository: Annotated[SettingsRepository, Depends(get_settings_repository)],
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
) -> SettingsService:
    return SettingsService(settings_repository, admin_repository)


def get_ebook_repository(session: DbSession) -> EbookRepository:
    return EbookRepository(session)


def get_video_repository(session: DbSession) -> VideoRepository:
    return VideoRepository(session)


def get_review_repository(session: DbSession) -> ReviewRepository:
    return ReviewRepository(session)


def get_order_repository(session: DbSession) -> OrderRepository:
    return OrderRepository(session)


def get_order_rate_limit_repository(redis: RedisClient) -> OrderRateLimitRepository:
    return OrderRateLimitRepository(redis)


def get_payment_state_repository(redis: RedisClient) -> PaymentStateRepository:
    return PaymentStateRepository(redis)


def get_coupon_repository(session: DbSession) -> CouponRepository:
    return CouponRepository(session)


def get_coupon_rate_limit_repository(redis: RedisClient) -> CouponRateLimitRepository:
    return CouponRateLimitRepository(redis)


def get_coupon_service(
    coupon_repository: Annotated[CouponRepository, Depends(get_coupon_repository)],
    ebook_repository: Annotated[EbookRepository, Depends(get_ebook_repository)],
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
    rate_limit_repository: Annotated[
        CouponRateLimitRepository, Depends(get_coupon_rate_limit_repository)
    ],
) -> CouponService:
    settings = get_settings()
    return CouponService(
        coupon_repository,
        ebook_repository,
        admin_repository,
        rate_limit_repository,
        rate_limit_attempts=settings.COUPON_VALIDATE_RATE_LIMIT_ATTEMPTS,
        rate_limit_window_seconds=settings.COUPON_VALIDATE_RATE_LIMIT_WINDOW_SECONDS,
    )


def get_payment_provider_registry() -> PaymentProviderRegistry:
    return get_payment_registry()


def get_task_queue() -> TaskQueue:
    return ArqTaskQueue()


def get_catalog_cache_repository(redis: RedisClient) -> CatalogCacheRepository:
    return CatalogCacheRepository(redis)


def get_order_service(
    order_repository: Annotated[OrderRepository, Depends(get_order_repository)],
    ebook_repository: Annotated[EbookRepository, Depends(get_ebook_repository)],
    settings_service: Annotated[SettingsService, Depends(get_settings_service)],
    payment_registry: Annotated[PaymentProviderRegistry, Depends(get_payment_provider_registry)],
    rate_limit_repository: Annotated[
        OrderRateLimitRepository, Depends(get_order_rate_limit_repository)
    ],
    cache_repository: Annotated[CatalogCacheRepository, Depends(get_catalog_cache_repository)],
    task_queue: Annotated[TaskQueue, Depends(get_task_queue)],
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
    payment_state_repository: Annotated[
        PaymentStateRepository, Depends(get_payment_state_repository)
    ],
    coupon_repository: Annotated[CouponRepository, Depends(get_coupon_repository)],
) -> OrderService:
    settings = get_settings()
    return OrderService(
        order_repository,
        ebook_repository,
        settings_service,
        payment_registry,
        rate_limit_repository,
        cache_repository,
        task_queue,
        admin_repository,
        payment_state_repository,
        provider_code=settings.PAYMENT_PROVIDER,
        rate_limit_attempts=settings.ORDER_RATE_LIMIT_ATTEMPTS,
        rate_limit_window_seconds=settings.ORDER_RATE_LIMIT_WINDOW_SECONDS,
        reconciliation_max_age_minutes=settings.ORDER_RECONCILIATION_MAX_AGE_MINUTES,
        reconciliation_interval_minutes=settings.ORDER_RECONCILIATION_INTERVAL_MINUTES,
        reconciliation_max_interval_minutes=settings.ORDER_RECONCILIATION_MAX_INTERVAL_MINUTES,
        task_batch_size=settings.ORDER_TASK_BATCH_SIZE,
        webhook_rate_limit_attempts=settings.MONEYFUSION_WEBHOOK_RATE_LIMIT_ATTEMPTS,
        webhook_rate_limit_window_seconds=settings.MONEYFUSION_WEBHOOK_RATE_LIMIT_WINDOW_SECONDS,
        coupon_repository=coupon_repository,
    )


def get_review_rate_limit_repository(redis: RedisClient) -> ReviewRateLimitRepository:
    return ReviewRateLimitRepository(redis)


def get_ebook_service(
    ebook_repository: Annotated[EbookRepository, Depends(get_ebook_repository)],
    review_repository: Annotated[ReviewRepository, Depends(get_review_repository)],
    order_repository: Annotated[OrderRepository, Depends(get_order_repository)],
    cache_repository: Annotated[CatalogCacheRepository, Depends(get_catalog_cache_repository)],
    rate_limit_repository: Annotated[
        ReviewRateLimitRepository, Depends(get_review_rate_limit_repository)
    ],
    settings_service: Annotated[SettingsService, Depends(get_settings_service)],
    storage_backend: Annotated[StorageBackend, Depends(get_storage_backend)],
    video_repository: Annotated[VideoRepository, Depends(get_video_repository)],
) -> EbookService:
    return EbookService(
        ebook_repository,
        review_repository,
        order_repository,
        cache_repository,
        rate_limit_repository,
        settings_service,
        storage_backend,
        video_repository,
    )


def get_cloudflare_stream_provider() -> CloudflareStreamProvider:
    settings = get_settings()
    return CloudflareStreamProvider(
        settings.CLOUDFLARE_ACCOUNT_ID or "",
        settings.CLOUDFLARE_STREAM_API_TOKEN or "",
        timeout=settings.HTTP_TIMEOUT_SECONDS,
    )


def get_external_url_provider() -> ExternalUrlProvider:
    return ExternalUrlProvider()


def get_video_service(
    video_repository: Annotated[VideoRepository, Depends(get_video_repository)],
    ebook_repository: Annotated[EbookRepository, Depends(get_ebook_repository)],
    cache_repository: Annotated[CatalogCacheRepository, Depends(get_catalog_cache_repository)],
    cloudflare_provider: Annotated[
        CloudflareStreamProvider, Depends(get_cloudflare_stream_provider)
    ],
    external_provider: Annotated[ExternalUrlProvider, Depends(get_external_url_provider)],
) -> VideoService:
    settings = get_settings()
    return VideoService(
        video_repository,
        ebook_repository,
        cache_repository,
        cloudflare_provider,
        external_provider,
        max_duration_seconds=settings.VIDEO_MAX_DURATION_SECONDS,
        max_size_bytes=settings.VIDEO_MAX_SIZE_BYTES,
        webhook_secret=settings.CLOUDFLARE_STREAM_WEBHOOK_SECRET,
    )


def get_download_repository(session: DbSession) -> DownloadRepository:
    return DownloadRepository(session)


def get_download_rate_limit_repository(redis: RedisClient) -> DownloadRateLimitRepository:
    return DownloadRateLimitRepository(redis)


def get_email_sender() -> EmailSender:
    return build_email_sender()


def get_watermark_service() -> WatermarkService:
    return WatermarkService(get_settings().WATERMARK_MAX_SOURCE_BYTES)


def get_delivery_token_service(
    download_repository: Annotated[DownloadRepository, Depends(get_download_repository)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
) -> DeliveryTokenService:
    settings = get_settings()
    return DeliveryTokenService(
        download_repository,
        email_sender,
        token_ttl_days=settings.DOWNLOAD_TOKEN_TTL_DAYS,
        max_downloads=settings.DOWNLOAD_MAX_DOWNLOADS,
        base_url=settings.download_base_url,
    )


def get_fulfillment_service(
    download_repository: Annotated[DownloadRepository, Depends(get_download_repository)],
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
    storage_backend: Annotated[StorageBackend, Depends(get_storage_backend)],
    watermark_service: Annotated[WatermarkService, Depends(get_watermark_service)],
    token_service: Annotated[DeliveryTokenService, Depends(get_delivery_token_service)],
) -> FulfillmentService:
    return FulfillmentService(
        download_repository,
        admin_repository,
        storage_backend,
        watermark_service,
        token_service,
    )


def get_download_service(
    download_repository: Annotated[DownloadRepository, Depends(get_download_repository)],
    rate_limit_repository: Annotated[
        DownloadRateLimitRepository, Depends(get_download_rate_limit_repository)
    ],
    admin_repository: Annotated[AdminRepository, Depends(get_admin_repository)],
    storage_backend: Annotated[StorageBackend, Depends(get_storage_backend)],
    watermark_service: Annotated[WatermarkService, Depends(get_watermark_service)],
    token_service: Annotated[DeliveryTokenService, Depends(get_delivery_token_service)],
) -> DownloadService:
    settings = get_settings()
    return DownloadService(
        download_repository,
        rate_limit_repository,
        admin_repository,
        storage_backend,
        watermark_service,
        token_service,
        resend_rate_limit_attempts=settings.DOWNLOAD_RESEND_RATE_LIMIT_ATTEMPTS,
        resend_rate_limit_window_seconds=settings.DOWNLOAD_RESEND_RATE_LIMIT_WINDOW_SECONDS,
        download_rate_limit_attempts=settings.DOWNLOAD_RATE_LIMIT_ATTEMPTS,
        download_rate_limit_window_seconds=settings.DOWNLOAD_RATE_LIMIT_WINDOW_SECONDS,
        presigned_ttl_seconds=settings.PRESIGNED_URL_TTL_SECONDS,
        max_trace_bytes=settings.WATERMARK_MAX_TRACE_BYTES,
        ip_hash_salt=settings.SECRET_KEY,
    )


def get_stats_repository(session: DbSession) -> StatsRepository:
    return StatsRepository(session)


def get_stats_cache_repository(redis: RedisClient) -> StatsCacheRepository:
    return StatsCacheRepository(redis)


def get_tracking_repository(redis: RedisClient) -> TrackingRepository:
    return TrackingRepository(redis)


def get_tracking_service(
    repository: Annotated[TrackingRepository, Depends(get_tracking_repository)],
) -> TrackingService:
    settings = get_settings()
    return TrackingService(
        repository,
        timezone=ZoneInfo(settings.STATS_TIMEZONE),
        rate_limit_attempts=settings.TRACK_RATE_LIMIT_ATTEMPTS,
        rate_limit_window_seconds=settings.TRACK_RATE_LIMIT_WINDOW_SECONDS,
    )


def get_stats_service(
    repository: Annotated[StatsRepository, Depends(get_stats_repository)],
    cache: Annotated[StatsCacheRepository, Depends(get_stats_cache_repository)],
) -> StatsService:
    settings = get_settings()
    return StatsService(
        repository,
        cache,
        timezone=ZoneInfo(settings.STATS_TIMEZONE),
        cache_ttl_seconds=settings.STATS_CACHE_TTL_SECONDS,
        max_range_days=settings.STATS_MAX_RANGE_DAYS,
        export_batch_size=settings.STATS_EXPORT_BATCH_SIZE,
    )


def get_stats_aggregation_service(
    repository: Annotated[StatsRepository, Depends(get_stats_repository)],
    tracking_repository: Annotated[TrackingRepository, Depends(get_tracking_repository)],
) -> StatsAggregationService:
    settings = get_settings()
    return StatsAggregationService(
        repository,
        tracking_repository,
        timezone=ZoneInfo(settings.STATS_TIMEZONE),
        retention_days=settings.STATS_PAGEVIEW_RETENTION_DAYS,
        batch_size=settings.STATS_EXPORT_BATCH_SIZE,
    )


def get_optional_access_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> str | None:
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    return credentials.credentials


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError()
    return await service.current_user(credentials.credentials)


async def require_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    return ensure_admin(user)


async def require_super_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    return ensure_super_admin(user)


HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]
SettingsServiceDep = Annotated[SettingsService, Depends(get_settings_service)]
EbookServiceDep = Annotated[EbookService, Depends(get_ebook_service)]
VideoServiceDep = Annotated[VideoService, Depends(get_video_service)]
OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
CouponServiceDep = Annotated[CouponService, Depends(get_coupon_service)]
DownloadServiceDep = Annotated[DownloadService, Depends(get_download_service)]
RequireAdminDep = Annotated[User, Depends(require_admin)]
RequireSuperAdminDep = Annotated[User, Depends(require_super_admin)]
OptionalAccessTokenDep = Annotated[str | None, Depends(get_optional_access_token)]
TrackingServiceDep = Annotated[TrackingService, Depends(get_tracking_service)]
StatsServiceDep = Annotated[StatsService, Depends(get_stats_service)]
