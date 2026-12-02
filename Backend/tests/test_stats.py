from collections.abc import AsyncIterator, Awaitable
from datetime import UTC, date, datetime, timedelta
from typing import Any, cast
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from app.core.deps import (
    get_admin_service,
    get_auth_service,
    get_settings_service,
    get_stats_service,
)
from app.db.session import get_redis_client, get_session
from app.models.enums import OrderStatus, UserRole
from app.repositories.admin import AdminRepository
from app.repositories.login_attempt import LoginAttemptRepository
from app.repositories.settings import SettingsRepository
from app.repositories.stats import StatsRepository
from app.repositories.stats_cache import StatsCacheRepository
from app.repositories.token import TokenRepository
from app.repositories.tracking import TrackingRepository
from app.schemas.tracking import PageViewCreate
from app.services.admin import AdminService
from app.services.auth import AuthService
from app.services.payment_provider import FakePaymentProvider, ProviderPaymentStatus
from app.services.settings import SettingsService
from app.services.stats import StatsService
from app.services.stats_aggregation import StatsAggregationService
from app.services.tracking import TrackingService, normalize_path, normalize_referrer, visitor_hash
from fakeredis.aioredis import FakeRedis
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis

from tests.conftest import TEST_FAKE_WEBHOOK_SECRET
from tests.support import InMemoryAdminRepository, InMemorySettingsRepository, seed_user
from tests.support_catalog import InMemoryEbookRepository, InMemoryOrderRepository
from tests.support_order import order_payload, seed_ebook
from tests.support_stats import FakeOrder, InMemoryStatsRepository

TIMEZONE = ZoneInfo("Africa/Niamey")
PASSWORD = "Password123!"


def make_stat_row(
    day: date,
    *,
    ebook_id: UUID | None = None,
    page_views: int = 0,
    unique_visitors: int = 0,
    orders_created: int = 0,
    orders_paid: int = 0,
    orders_refunded: int = 0,
    revenue: int = 0,
    refunded_amount: int = 0,
) -> dict[str, Any]:
    return {
        "id": uuid4(),
        "date": day,
        "ebook_id": ebook_id,
        "page_views": page_views,
        "unique_visitors": unique_visitors,
        "orders_created": orders_created,
        "orders_paid": orders_paid,
        "orders_refunded": orders_refunded,
        "revenue": revenue,
        "refunded_amount": refunded_amount,
    }


@pytest.fixture
def stats_repository() -> InMemoryStatsRepository:
    return InMemoryStatsRepository()


@pytest.fixture
def stats_service(
    stats_repository: InMemoryStatsRepository,
    fake_redis: FakeRedis,
) -> StatsService:
    return StatsService(
        cast(StatsRepository, stats_repository),
        StatsCacheRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        cache_ttl_seconds=60,
        max_range_days=366,
        export_batch_size=500,
    )


@pytest.fixture
async def stats_client(
    app: FastAPI,
    repository: InMemoryAdminRepository,
    settings_repository: InMemorySettingsRepository,
    fake_redis: FakeRedis,
    stats_service: StatsService,
) -> AsyncIterator[AsyncClient]:
    admin_repository = cast(AdminRepository, repository)
    token_repository = TokenRepository(cast(Redis, fake_redis))
    login_attempt_repository = LoginAttemptRepository(cast(Redis, fake_redis))
    settings_service = SettingsService(
        cast(SettingsRepository, settings_repository),
        admin_repository,
    )
    app.dependency_overrides[get_auth_service] = lambda: AuthService(
        admin_repository,
        token_repository,
        login_attempt_repository,
    )
    app.dependency_overrides[get_admin_service] = lambda: AdminService(
        admin_repository,
        token_repository,
    )
    app.dependency_overrides[get_settings_service] = lambda: settings_service
    app.dependency_overrides[get_stats_service] = lambda: stats_service
    app.state.maintenance_settings_provider = settings_service.get_settings
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()
    app.state.maintenance_settings_provider = None


async def login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200
    return str(response.json()["access_token"])


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def queue_length(redis: FakeRedis) -> int:
    return int(await cast(Awaitable[int], redis.llen("stats:pageviews:queue")))


async def test_normalize_path_strips_query_and_identifiers() -> None:
    assert normalize_path("/ebooks/guide-prebook?utm=1#top") == "/ebooks/guide-prebook"
    assert normalize_path("/orders/550e8400-e29b-41d4-a716-446655440000") == "/orders/:id"
    assert normalize_path("/orders/12345/") == "/orders/:id"
    assert normalize_path("//ebooks///guide//") == "/ebooks/guide"


async def test_normalize_referrer_keeps_domain() -> None:
    assert normalize_referrer("https://www.Example.com/page?x=1") == "example.com"
    assert normalize_referrer("example.com/path") == "example.com"
    assert normalize_referrer(None) is None
    assert normalize_referrer("") is None


async def test_tracking_ignores_bots(fake_redis: FakeRedis) -> None:
    service = TrackingService(
        TrackingRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        rate_limit_attempts=10,
        rate_limit_window_seconds=60,
    )

    recorded = await service.record(
        PageViewCreate(path="/ebooks/guide"),
        "127.0.0.1",
        "Googlebot/2.1",
    )

    assert recorded is False
    assert await queue_length(fake_redis) == 0


async def test_tracking_rate_limits_by_ip(fake_redis: FakeRedis) -> None:
    service = TrackingService(
        TrackingRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        rate_limit_attempts=2,
        rate_limit_window_seconds=60,
    )
    payload = PageViewCreate(path="/ebooks/guide")

    first = await service.record(payload, "127.0.0.1", "Mozilla/5.0")
    second = await service.record(payload, "127.0.0.1", "Mozilla/5.0")
    third = await service.record(payload, "127.0.0.1", "Mozilla/5.0")

    assert (first, second, third) == (True, True, False)
    assert await queue_length(fake_redis) == 2


async def test_daily_salt_changes_visitor_hash(fake_redis: FakeRedis) -> None:
    repository = TrackingRepository(cast(Redis, fake_redis))
    first_salt = await repository.daily_salt(date(2026, 1, 1))
    same_salt = await repository.daily_salt(date(2026, 1, 1))
    second_salt = await repository.daily_salt(date(2026, 1, 2))

    assert first_salt == same_salt
    assert first_salt != second_salt
    assert visitor_hash(first_salt, "127.0.0.1", "Mozilla/5.0") != visitor_hash(
        second_salt,
        "127.0.0.1",
        "Mozilla/5.0",
    )


async def test_tracking_endpoint_does_not_touch_database(
    app: FastAPI,
    fake_redis: FakeRedis,
) -> None:
    async def fail_database() -> None:
        raise AssertionError("La base ne doit pas être utilisée.")

    app.dependency_overrides[get_redis_client] = lambda: fake_redis
    app.dependency_overrides[get_session] = fail_database
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/track/pageview",
            json={"path": "/ebooks/guide", "referrer": "https://example.com/page"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
    app.dependency_overrides.clear()

    assert response.status_code == 204
    assert await queue_length(fake_redis) == 1


async def test_flush_page_views_inserts_in_batch(
    fake_redis: FakeRedis,
    stats_repository: InMemoryStatsRepository,
) -> None:
    tracking_repository = TrackingRepository(cast(Redis, fake_redis))
    service = StatsAggregationService(
        cast(StatsRepository, stats_repository),
        tracking_repository,
        timezone=TIMEZONE,
        retention_days=90,
        batch_size=10,
    )
    created_at = datetime(2026, 1, 15, 12, tzinfo=UTC).isoformat()
    for index in range(3):
        await tracking_repository.enqueue(
            {
                "path": f"/page/{index}",
                "visitor_hash": "a" * 64,
                "referrer": None,
                "created_at": created_at,
            }
        )

    inserted = await service.flush_page_views()
    second = await service.flush_page_views()

    assert inserted == 3
    assert second == 0
    assert len(stats_repository.page_views) == 3
    assert await queue_length(fake_redis) == 0


async def test_aggregation_is_idempotent(
    stats_repository: InMemoryStatsRepository,
    fake_redis: FakeRedis,
) -> None:
    ebook_id = uuid4()
    stats_repository.ebooks[ebook_id] = ("Guide", "guide")
    created_at = datetime(2026, 1, 15, 12, tzinfo=UTC)
    stats_repository.page_views.append(
        {
            "path": "/ebooks/guide",
            "visitor_hash": "a" * 64,
            "referrer": None,
            "created_at": created_at,
        }
    )
    stats_repository.orders.append(
        FakeOrder(
            id=uuid4(),
            ebook_id=ebook_id,
            amount=5000,
            status=OrderStatus.PAID,
            created_at=created_at,
            paid_at=created_at,
        )
    )
    service = StatsAggregationService(
        cast(StatsRepository, stats_repository),
        TrackingRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        retention_days=90,
        batch_size=10,
    )

    await service.aggregate_day(date(2026, 1, 15))
    first = dict(stats_repository.daily)
    await service.aggregate_day(date(2026, 1, 15))

    assert len(stats_repository.daily) == 2
    assert stats_repository.daily == first
    global_row = stats_repository.daily[(date(2026, 1, 15), None)]
    assert global_row["page_views"] == 1
    assert global_row["unique_visitors"] == 1
    assert global_row["orders_paid"] == 1
    assert global_row["revenue"] == 5000
    ebook_row = stats_repository.daily[(date(2026, 1, 15), ebook_id)]
    assert ebook_row["page_views"] == 1


async def test_aggregation_uses_timezone_day_boundaries(
    stats_repository: InMemoryStatsRepository,
    fake_redis: FakeRedis,
) -> None:
    stats_repository.page_views.extend(
        [
            {
                "path": "/first",
                "visitor_hash": "a" * 64,
                "referrer": None,
                "created_at": datetime(2026, 1, 1, 22, 30, tzinfo=UTC),
            },
            {
                "path": "/second",
                "visitor_hash": "b" * 64,
                "referrer": None,
                "created_at": datetime(2026, 1, 1, 23, 30, tzinfo=UTC),
            },
        ]
    )
    service = StatsAggregationService(
        cast(StatsRepository, stats_repository),
        TrackingRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        retention_days=90,
        batch_size=10,
    )

    await service.aggregate_day(date(2026, 1, 1))
    await service.aggregate_day(date(2026, 1, 2))

    assert stats_repository.daily[(date(2026, 1, 1), None)]["page_views"] == 1
    assert stats_repository.daily[(date(2026, 1, 2), None)]["page_views"] == 1


async def test_refunds_are_subtracted(
    stats_repository: InMemoryStatsRepository,
    stats_service: StatsService,
    fake_redis: FakeRedis,
) -> None:
    ebook_id = uuid4()
    stats_repository.ebooks[ebook_id] = ("Guide", "guide")
    paid_at = datetime(2026, 1, 15, 12, tzinfo=UTC)
    stats_repository.orders.append(
        FakeOrder(
            id=uuid4(),
            ebook_id=ebook_id,
            amount=5000,
            status=OrderStatus.REFUNDED,
            created_at=paid_at,
            paid_at=paid_at,
        )
    )
    service = StatsAggregationService(
        cast(StatsRepository, stats_repository),
        TrackingRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        retention_days=90,
        batch_size=10,
    )
    await service.aggregate_day(date(2026, 1, 15))

    overview = await stats_service.overview(date(2026, 1, 15), date(2026, 1, 15))

    assert overview.revenue == 0
    assert overview.orders_paid == 1
    row = stats_repository.daily[(date(2026, 1, 15), None)]
    assert row["revenue"] == 5000
    assert row["refunded_amount"] == 5000


async def test_timeseries_fills_empty_days(
    stats_repository: InMemoryStatsRepository,
    stats_service: StatsService,
) -> None:
    await stats_repository.upsert_daily_stats(
        [make_stat_row(date(2026, 1, 2), page_views=5, unique_visitors=3)]
    )

    series = await stats_service.timeseries(
        "visits",
        "day",
        date(2026, 1, 1),
        date(2026, 1, 3),
    )

    assert [point.period for point in series.points] == [
        date(2026, 1, 1),
        date(2026, 1, 2),
        date(2026, 1, 3),
    ]
    assert [point.value for point in series.points] == [0, 5, 0]


async def test_overview_compares_previous_period(
    stats_repository: InMemoryStatsRepository,
    stats_service: StatsService,
) -> None:
    await stats_repository.upsert_daily_stats(
        [
            make_stat_row(
                date(2026, 1, 8),
                page_views=4,
                unique_visitors=2,
                orders_paid=1,
                revenue=500,
            ),
            make_stat_row(
                date(2026, 1, 9),
                page_views=0,
                unique_visitors=0,
                orders_paid=0,
                revenue=0,
            ),
            make_stat_row(
                date(2026, 1, 10),
                page_views=6,
                unique_visitors=3,
                orders_paid=1,
                revenue=400,
            ),
            make_stat_row(
                date(2026, 1, 11),
                page_views=4,
                unique_visitors=2,
                orders_paid=1,
                revenue=600,
            ),
        ]
    )

    overview = await stats_service.overview(date(2026, 1, 10), date(2026, 1, 11))

    assert overview.revenue == 1000
    assert overview.orders_paid == 2
    assert overview.average_order_value == 500.0
    assert overview.page_views == 10
    assert overview.unique_visitors == 5
    assert overview.conversion_rate == 40.0
    assert overview.previous.revenue == 500
    assert overview.previous.orders_paid == 1
    assert overview.comparison["revenue"] == 100.0
    assert overview.comparison["orders_paid"] == 100.0


async def test_overview_is_cached(
    stats_repository: InMemoryStatsRepository,
    stats_service: StatsService,
) -> None:
    await stats_repository.upsert_daily_stats(
        [make_stat_row(date(2026, 1, 10), page_views=1, unique_visitors=1)]
    )

    await stats_service.overview(date(2026, 1, 10), date(2026, 1, 10))
    calls = stats_repository.list_daily_stats_calls
    await stats_service.overview(date(2026, 1, 10), date(2026, 1, 10))

    assert stats_repository.list_daily_stats_calls == calls


async def test_export_requires_super_admin(
    stats_client: AsyncClient,
    repository: InMemoryAdminRepository,
    stats_repository: InMemoryStatsRepository,
) -> None:
    ebook_id = uuid4()
    stats_repository.ebooks[ebook_id] = ("Guide", "guide")
    stats_repository.orders.append(
        FakeOrder(
            id=uuid4(),
            ebook_id=ebook_id,
            amount=5000,
            status=OrderStatus.PAID,
            created_at=datetime(2026, 1, 15, 12, tzinfo=UTC),
            paid_at=datetime(2026, 1, 15, 12, tzinfo=UTC),
            buyer_email="buyer@example.com",
        )
    )
    await seed_user(repository, "admin@prebook.io", UserRole.ADMIN)
    await seed_user(repository, "super@prebook.io", UserRole.SUPER_ADMIN)
    admin_token = await login(stats_client, "admin@prebook.io")
    super_token = await login(stats_client, "super@prebook.io")

    forbidden = await stats_client.get(
        "/api/v1/admin/stats/export.csv?from=2026-01-15&to=2026-01-15",
        headers=auth_header(admin_token),
    )
    allowed = await stats_client.get(
        "/api/v1/admin/stats/export.csv?from=2026-01-15&to=2026-01-15",
        headers=auth_header(super_token),
    )

    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert allowed.headers["content-type"].startswith("text/csv")
    assert "buyer@example.com" in allowed.text
    assert "public_id,created_at" in allowed.text


async def test_retention_purges_old_page_views(
    stats_repository: InMemoryStatsRepository,
    fake_redis: FakeRedis,
) -> None:
    now = datetime.now(UTC)
    stats_repository.page_views.extend(
        [
            {
                "path": "/old",
                "visitor_hash": "a" * 64,
                "referrer": None,
                "created_at": now - timedelta(days=100),
            },
            {
                "path": "/recent",
                "visitor_hash": "b" * 64,
                "referrer": None,
                "created_at": now - timedelta(days=10),
            },
        ]
    )
    service = StatsAggregationService(
        cast(StatsRepository, stats_repository),
        TrackingRepository(cast(Redis, fake_redis)),
        timezone=TIMEZONE,
        retention_days=90,
        batch_size=10,
    )

    deleted = await service.purge_page_views()

    assert deleted == 1
    assert len(stats_repository.page_views) == 1
    assert stats_repository.page_views[0]["path"] == "/recent"


async def test_webhook_populates_payment_details(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    fake_payment_provider: FakePaymentProvider,
) -> None:
    await seed_ebook(ebook_repository)
    response = await order_client.post("/api/v1/orders", json=order_payload())
    assert response.status_code == 201
    public_id = UUID(response.json()["public_id"])
    reference = f"fake_{public_id}"
    fake_payment_provider.set_status(reference, ProviderPaymentStatus.SUCCEEDED)

    webhook = await order_client.post(
        "/api/v1/webhooks/payments/fake",
        json={
            "reference": reference,
            "status": "succeeded",
            "net_amount": 7000,
            "payment_method": "wave",
        },
        headers={"Secret-Hash": TEST_FAKE_WEBHOOK_SECRET},
    )

    assert webhook.status_code == 204
    order = order_repository.orders[public_id]
    assert order.payment_method_used == "wave"
    assert order.net_amount == 7000
