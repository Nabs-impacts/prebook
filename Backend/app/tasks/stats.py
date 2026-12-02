from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from zoneinfo import ZoneInfo

from app.core.config import get_settings
from app.db.session import get_redis_client, get_session_factory
from app.repositories.stats import StatsRepository
from app.repositories.tracking import TrackingRepository
from app.services.stats_aggregation import StatsAggregationService


@asynccontextmanager
async def stats_aggregation_service() -> AsyncIterator[StatsAggregationService]:
    settings = get_settings()
    redis = get_redis_client()
    async with get_session_factory()() as session:
        yield StatsAggregationService(
            StatsRepository(session),
            TrackingRepository(redis),
            timezone=ZoneInfo(settings.STATS_TIMEZONE),
            retention_days=settings.STATS_PAGEVIEW_RETENTION_DAYS,
            batch_size=settings.STATS_EXPORT_BATCH_SIZE,
        )


async def flush_page_views(ctx: dict[str, Any]) -> int:
    async with stats_aggregation_service() as service:
        return await service.flush_page_views()


async def aggregate_daily_stats(ctx: dict[str, Any]) -> int:
    async with stats_aggregation_service() as service:
        return await service.aggregate_recent()


async def purge_page_views(ctx: dict[str, Any]) -> int:
    async with stats_aggregation_service() as service:
        return await service.purge_page_views()
