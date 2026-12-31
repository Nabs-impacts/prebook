import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from app.core.errors import ConflictError, NotFoundError
from app.core.security import hash_token
from app.models.enums import AdminAuditAction, FulfillmentStatus, OrderStatus, UserRole
from app.models.order import Order
from app.services.download import DownloadService
from app.services.email import FakeEmailSender
from app.services.fulfillment import FulfillmentService
from app.services.order import OrderService
from httpx import AsyncClient

from tests.support import InMemoryAdminRepository, seed_user
from tests.support_catalog import InMemoryEbookRepository, InMemoryOrderRepository
from tests.support_download import (
    InMemoryDownloadRepository,
    InMemoryStorageBackend,
    build_order,
    build_pdf_bytes,
)
from tests.support_order import FakeTaskQueue, seed_ebook

PASSWORD = "Password123!"
CLAIM_TOKEN = "claim-secret-token-0123456789abcdef"


async def login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200
    return str(response.json()["access_token"])


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def set_claim(
    order: Order,
    token: str = CLAIM_TOKEN,
    expires_in: timedelta = timedelta(minutes=30),
) -> None:
    order.claim_token_hash = hash_token(token)
    order.claim_token_expires_at = datetime.now(UTC) + expires_in


async def prepare_claimable_order(
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
    *,
    status: OrderStatus = OrderStatus.PAID,
    fulfillment: FulfillmentStatus = FulfillmentStatus.DONE,
    token: str = CLAIM_TOKEN,
    expires_in: timedelta = timedelta(minutes=30),
) -> Order:
    ebook = await seed_ebook(ebook_repository)
    ebook.pdf_storage_key = f"pdfs/{uuid4().hex}.pdf"
    storage.files[ebook.pdf_storage_key] = build_pdf_bytes()
    order = build_order(ebook, status=status, fulfillment_status=FulfillmentStatus.PENDING)
    order_repository.orders[order.id] = order
    order_repository._reindex()
    if status is OrderStatus.PAID and fulfillment is not FulfillmentStatus.PENDING:
        await fulfillment_service.fulfill(order.id)
        if fulfillment is FulfillmentStatus.FAILED:
            order.fulfillment_status = FulfillmentStatus.FAILED
    set_claim(order, token, expires_in)
    return order


async def test_create_order_returns_claim_token_only_once(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
) -> None:
    await seed_ebook(ebook_repository, price=0)

    created = await order_client.post(
        "/api/v1/orders",
        json={
            "ebook_slug": "guide-prebook",
            "buyer_name": "Acheteur",
            "buyer_email": "buyer@example.com",
        },
        headers={"Idempotency-Key": "claim-key-1"},
    )
    assert created.status_code == 201
    first = created.json()
    assert first["status"] == "paid"
    assert first["claim_token"]

    replay = await order_client.post(
        "/api/v1/orders",
        json={
            "ebook_slug": "guide-prebook",
            "buyer_name": "Acheteur",
            "buyer_email": "buyer@example.com",
        },
        headers={"Idempotency-Key": "claim-key-1"},
    )
    assert replay.status_code == 201
    assert replay.json()["claim_token"] is None

    duplicate = await order_client.post(
        "/api/v1/orders",
        json={
            "ebook_slug": "guide-prebook",
            "buyer_name": "Autre Nom",
            "buyer_email": "buyer@example.com",
        },
    )
    assert duplicate.status_code == 201
    assert duplicate.json()["public_id"] is None
    assert duplicate.json()["claim_token"] is None


async def test_claim_download_issues_single_use_url(
    download_service: DownloadService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
    )

    url = await download_service.claim_download(order.id, CLAIM_TOKEN, "127.0.0.1")

    assert "/downloads/" in url
    token = url.rsplit("/", 1)[-1]
    target = await download_service.request_download(token, "127.0.0.2", "pytest")
    assert target.filename.endswith(".pdf")

    with pytest.raises(ConflictError):
        await download_service.claim_download(order.id, CLAIM_TOKEN, "127.0.0.3")


async def test_claim_download_rejects_wrong_token(
    download_service: DownloadService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
    )

    with pytest.raises(NotFoundError):
        await download_service.claim_download(order.id, "wrong-token-value", "127.0.0.1")
    assert order.claim_token_used_at is None


async def test_claim_download_rejects_unpaid_and_refunded(
    download_service: DownloadService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    pending = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        status=OrderStatus.PENDING,
        fulfillment=FulfillmentStatus.PENDING,
    )
    refunded = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        status=OrderStatus.REFUNDED,
        fulfillment=FulfillmentStatus.PENDING,
    )

    for order in (pending, refunded):
        with pytest.raises(ConflictError):
            await download_service.claim_download(order.id, CLAIM_TOKEN, "127.0.0.1")


async def test_claim_download_rejects_when_file_not_ready(
    download_service: DownloadService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        fulfillment=FulfillmentStatus.PENDING,
    )

    with pytest.raises(ConflictError, match="préparation"):
        await download_service.claim_download(order.id, CLAIM_TOKEN, "127.0.0.1")
    assert order.claim_token_used_at is None


async def test_claim_download_rejects_expired_token(
    download_service: DownloadService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        expires_in=timedelta(minutes=-1),
    )

    with pytest.raises(ConflictError, match="expiré"):
        await download_service.claim_download(order.id, CLAIM_TOKEN, "127.0.0.1")


async def test_claim_download_concurrent_double_click(
    download_service: DownloadService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
    )

    results = await asyncio.gather(
        *(
            download_service.claim_download(order.id, CLAIM_TOKEN, f"10.1.0.{index}")
            for index in range(4)
        ),
        return_exceptions=True,
    )

    successes = [r for r in results if isinstance(r, str)]
    failures = [r for r in results if isinstance(r, ConflictError)]
    assert len(successes) == 1
    assert len(failures) == 3


async def test_claim_download_http_endpoint(
    download_client: AsyncClient,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
    )

    first = await download_client.post(
        f"/api/v1/orders/{order.id}/claim-download",
        json={"token": CLAIM_TOKEN},
    )
    second = await download_client.post(
        f"/api/v1/orders/{order.id}/claim-download",
        json={"token": CLAIM_TOKEN},
    )
    unknown = await download_client.post(
        f"/api/v1/orders/{uuid4()}/claim-download",
        json={"token": CLAIM_TOKEN},
    )

    assert first.status_code == 200
    assert first.json()["download_url"].startswith("https://prebook.test/api/v1/downloads/")
    assert second.status_code == 409
    assert unknown.status_code == 404


async def test_public_resend_triggers_pending_fulfillment(
    download_client: AsyncClient,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
    email_sender: FakeEmailSender,
) -> None:
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        fulfillment=FulfillmentStatus.PENDING,
    )

    response = await download_client.post(
        "/api/v1/downloads/resend",
        json={"order_public_id": str(order.id), "email": order.buyer_email},
    )

    assert response.status_code == 200
    assert order.fulfillment_status is FulfillmentStatus.DONE
    assert len(email_sender.messages) == 1
    assert order.id in download_repository.watermarked_files


async def test_admin_resend_delivery_failed_fulfillment(
    download_client: AsyncClient,
    repository: InMemoryAdminRepository,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    email_sender: FakeEmailSender,
) -> None:
    await seed_user(repository, "admin@example.com", UserRole.ADMIN)
    admin_token = await login(download_client, "admin@example.com")
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        fulfillment=FulfillmentStatus.FAILED,
    )

    response = await download_client.post(
        f"/api/v1/admin/orders/{order.id}/resend-delivery",
        headers=auth_header(admin_token),
    )

    assert response.status_code == 200
    assert order.fulfillment_status is FulfillmentStatus.DONE
    assert len(email_sender.messages) == 2
    assert any(
        log.action is AdminAuditAction.ORDER_DELIVERY_RESENT for log in repository.audit_logs
    )


async def test_admin_resend_delivery_requires_paid_order(
    download_client: AsyncClient,
    repository: InMemoryAdminRepository,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
) -> None:
    await seed_user(repository, "admin@example.com", UserRole.ADMIN)
    admin_token = await login(download_client, "admin@example.com")
    order = await prepare_claimable_order(
        ebook_repository,
        order_repository,
        download_storage,
        fulfillment_service,
        status=OrderStatus.PENDING,
        fulfillment=FulfillmentStatus.PENDING,
    )

    response = await download_client.post(
        f"/api/v1/admin/orders/{order.id}/resend-delivery",
        headers=auth_header(admin_token),
    )

    assert response.status_code == 409


async def test_reconcile_reenqueues_stale_fulfillment(
    order_service: OrderService,
    fake_task_queue: FakeTaskQueue,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    ebook = await seed_ebook(ebook_repository)
    stale = build_order(ebook, status=OrderStatus.PAID)
    stale.paid_at = datetime.now(UTC) - timedelta(minutes=45)
    order_repository.orders[stale.id] = stale
    order_repository._reindex()
    fresh = build_order(ebook, status=OrderStatus.PAID)
    fresh.paid_at = datetime.now(UTC)
    order_repository.orders[fresh.id] = fresh
    order_repository._reindex()

    await order_service.reconcile_payment_orders()

    assert stale.id in fake_task_queue.fulfilled
    assert fresh.id not in fake_task_queue.fulfilled
