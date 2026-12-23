import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any, cast
from uuid import UUID

import httpx
import pytest
from app.core.deps import (
    get_admin_service,
    get_auth_service,
    get_order_service,
    get_settings_service,
)
from app.models.enums import OrderStatus
from app.repositories.admin import AdminRepository
from app.repositories.catalog_cache import CatalogCacheRepository
from app.repositories.ebook import EbookRepository
from app.repositories.login_attempt import LoginAttemptRepository
from app.repositories.order import OrderRepository
from app.repositories.order_rate_limit import OrderRateLimitRepository
from app.repositories.payment_state import PaymentStateRepository
from app.repositories.settings import SettingsRepository
from app.repositories.token import TokenRepository
from app.services.admin import AdminService
from app.services.auth import AuthService
from app.services.order import OrderService
from app.services.payment_provider import MoneyFusionProvider, PaymentProviderRegistry
from app.services.settings import SettingsService
from fakeredis.aioredis import FakeRedis
from fastapi import FastAPI
from httpx import AsyncClient
from redis.asyncio import Redis

from tests.support import InMemoryAdminRepository, InMemorySettingsRepository
from tests.support_catalog import InMemoryEbookRepository, InMemoryOrderRepository
from tests.support_order import FakeTaskQueue, order_payload, seed_ebook

WEBHOOK_SECRET = "mf-webhook-path-secret"
API_URL = "https://moneyfusion.example/api/creer"
STATUS_BASE_URL = "https://pay.moneyfusion.net"
FRONTEND_BASE_URL = "https://frontend.test"
API_PUBLIC_BASE_URL = "https://api.test"
TOKEN = "mf_token_123"


class FakeMoneyFusionServer:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.statuses: dict[str, dict[str, Any]] = {}
        self.status_requests = 0

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path.endswith("/api/creer"):
            payload = json.loads(request.content)
            self.created.append(payload)
            return httpx.Response(
                200,
                json={
                    "statut": True,
                    "token": TOKEN,
                    "message": "Créé",
                    "url": f"https://pay.moneyfusion.net/pay/{TOKEN}",
                },
            )
        if request.method == "GET" and "/paiementNotif/" in request.url.path:
            self.status_requests += 1
            token = request.url.path.rsplit("/", 1)[-1]
            data = self.statuses.get(token)
            if data is None:
                return httpx.Response(404, json={"statut": False})
            return httpx.Response(200, json={"statut": True, "data": data})
        return httpx.Response(404, json={"statut": False})

    def set_status(self, token: str, **values: Any) -> None:
        self.statuses[token] = values


@pytest.fixture
def mf_server() -> FakeMoneyFusionServer:
    return FakeMoneyFusionServer()


@pytest.fixture
def mf_provider(mf_server: FakeMoneyFusionServer) -> MoneyFusionProvider:
    return MoneyFusionProvider(
        API_URL,
        STATUS_BASE_URL,
        WEBHOOK_SECRET,
        FRONTEND_BASE_URL,
        API_PUBLIC_BASE_URL,
        ttl_minutes=30,
        transport=mf_server.transport,
    )


@pytest.fixture
def mf_registry(mf_provider: MoneyFusionProvider) -> PaymentProviderRegistry:
    return PaymentProviderRegistry({"moneyfusion": mf_provider})


@pytest.fixture
def mf_service(
    order_repository: InMemoryOrderRepository,
    ebook_repository: InMemoryEbookRepository,
    repository: InMemoryAdminRepository,
    settings_repository: InMemorySettingsRepository,
    fake_redis: FakeRedis,
    mf_registry: PaymentProviderRegistry,
    fake_task_queue: FakeTaskQueue,
) -> OrderService:
    settings_service = SettingsService(
        cast(SettingsRepository, settings_repository),
        cast(AdminRepository, repository),
    )
    return OrderService(
        cast(OrderRepository, order_repository),
        cast(EbookRepository, ebook_repository),
        settings_service,
        mf_registry,
        OrderRateLimitRepository(cast(Redis, fake_redis)),
        CatalogCacheRepository(cast(Redis, fake_redis)),
        fake_task_queue,
        cast(AdminRepository, repository),
        PaymentStateRepository(cast(Redis, fake_redis)),
        provider_code="moneyfusion",
        rate_limit_attempts=100,
        rate_limit_window_seconds=60,
        reconciliation_max_age_minutes=120,
        reconciliation_interval_minutes=2,
        reconciliation_max_interval_minutes=30,
        task_batch_size=100,
    )


@pytest.fixture
async def mf_client(
    app: FastAPI,
    repository: InMemoryAdminRepository,
    settings_repository: InMemorySettingsRepository,
    fake_redis: FakeRedis,
    mf_service: OrderService,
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
    app.dependency_overrides[get_order_service] = lambda: mf_service
    app.state.maintenance_settings_provider = settings_service.get_settings

    transport = httpx.ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()


async def create_mf_order(
    client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    *,
    price: int = 7500,
) -> dict[str, Any]:
    await seed_ebook(ebook_repository, price=price)
    response = await client.post("/api/v1/orders", json=order_payload())
    assert response.status_code == 201
    return cast(dict[str, Any], response.json())


async def post_mf_webhook(
    client: AsyncClient,
    payload: dict[str, Any],
    *,
    secret: str = WEBHOOK_SECRET,
) -> Any:
    return await client.post(
        f"/api/v1/webhooks/payments/moneyfusion/{secret}",
        json=payload,
    )


async def test_create_payment_payload_and_phone_normalization(
    mf_client: AsyncClient,
    mf_server: FakeMoneyFusionServer,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    await seed_ebook(ebook_repository, price=7500)
    payload = order_payload()
    payload["buyer_phone"] = "+227 90 12 34 56"
    response = await mf_client.post("/api/v1/orders", json=payload)
    assert response.status_code == 201
    body = response.json()
    order_id = body["public_id"]
    assert body["provider"] == "moneyfusion"
    assert body["payment_url"] == f"https://pay.moneyfusion.net/pay/{TOKEN}"
    assert mf_server.created == [
        {
            "totalPrice": 7500,
            "article": [{"nom": f"Commande {order_id}", "prix": 7500}],
            "numeroSend": "+22790123456",
            "nomclient": "Acheteur Test",
            "personal_Info": [{"order_id": order_id}],
            "return_url": f"{FRONTEND_BASE_URL}/orders/{order_id}",
            "webhook_url": (
                f"{API_PUBLIC_BASE_URL}/api/v1/webhooks/payments/moneyfusion/{WEBHOOK_SECRET}"
            ),
        }
    ]
    order = order_repository.orders[UUID(order_id)]
    assert not hasattr(order, "buyer_phone")


async def test_invalid_phone_is_rejected(
    mf_client: AsyncClient,
    mf_server: FakeMoneyFusionServer,
) -> None:
    payload = order_payload()
    payload["buyer_phone"] = "12345"
    response = await mf_client.post("/api/v1/orders", json=payload)
    assert response.status_code == 422
    assert mf_server.created == []


async def test_webhook_verifies_status_and_marks_paid(
    mf_client: AsyncClient,
    mf_server: FakeMoneyFusionServer,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    created = await create_mf_order(mf_client, ebook_repository)
    mf_server.set_status(
        TOKEN,
        statut="paid",
        Montant=7400,
        frais=100,
        moyen="wave",
        numeroTransaction="mf_tx_1",
    )
    response = await post_mf_webhook(
        mf_client,
        {
            "event": "payin.session.completed",
            "tokenPay": TOKEN,
            "Montant": 999999,
            "frais": 0,
        },
    )
    assert response.status_code == 200
    order = order_repository.orders[UUID(created["public_id"])]
    assert order.status is OrderStatus.PAID
    assert order.net_amount == 7400
    assert order.payment_method_used == "wave"
    replay = await post_mf_webhook(mf_client, {"tokenPay": TOKEN})
    assert replay.status_code == 200
    assert order.status is OrderStatus.PAID


async def test_webhook_lower_amount_triggers_manual_review(
    mf_client: AsyncClient,
    mf_server: FakeMoneyFusionServer,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    created = await create_mf_order(mf_client, ebook_repository)
    mf_server.set_status(TOKEN, statut="paid", Montant=100, frais=50, moyen="wave")
    response = await post_mf_webhook(mf_client, {"tokenPay": TOKEN})
    assert response.status_code == 200
    order = order_repository.orders[UUID(created["public_id"])]
    assert order.status is OrderStatus.MANUAL_REVIEW
    assert order.payment_failure_reason == "amount_mismatch"
    assert order.net_amount == 100


async def test_webhook_unknown_token_and_wrong_secret(
    mf_client: AsyncClient,
    mf_server: FakeMoneyFusionServer,
) -> None:
    unknown = await post_mf_webhook(mf_client, {"tokenPay": "inconnu"})
    assert unknown.status_code == 200
    wrong = await post_mf_webhook(
        mf_client,
        {"tokenPay": TOKEN},
        secret="mauvais-secret",
    )
    assert wrong.status_code == 404
    generic = await mf_client.post(
        "/api/v1/webhooks/payments/moneyfusion",
        json={"tokenPay": TOKEN},
    )
    assert generic.status_code == 404
    assert mf_server.status_requests == 0


async def test_failure_stays_pending_until_ttl_then_fails(
    mf_client: AsyncClient,
    mf_server: FakeMoneyFusionServer,
    mf_service: OrderService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    created = await create_mf_order(mf_client, ebook_repository)
    mf_server.set_status(TOKEN, statut="no paid", Montant=0, frais=0)
    failed = await post_mf_webhook(mf_client, {"tokenPay": TOKEN})
    assert failed.status_code == 200
    order = order_repository.orders[UUID(created["public_id"])]
    assert order.status is OrderStatus.PENDING
    assert order.payment_failure_reason == "no paid"
    order.payment_expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await order_repository.commit()
    mf_server.set_status(TOKEN, statut="pending", Montant=7400, frais=100)
    changed = await mf_service.reconcile_payment_orders()
    assert changed == 1
    assert order.status.value == "failed"
