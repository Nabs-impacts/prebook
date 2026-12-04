import asyncio
import io
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pikepdf
import pytest
from app.core.errors import NotFoundError, TooManyRequestsError
from app.models.ebook import Ebook
from app.models.enums import AdminAuditAction, FulfillmentStatus, OrderStatus, UserRole
from app.models.order import Order
from app.services.delivery import DeliveryTokenService
from app.services.download import DownloadService
from app.services.email import FakeEmailSender
from app.services.fulfillment import FulfillmentService
from app.services.order import OrderService
from app.services.watermark import WatermarkContext, WatermarkService
from httpx import AsyncClient
from pypdf import PdfReader, PdfWriter

from tests.support import InMemoryAdminRepository, seed_user
from tests.support_catalog import InMemoryEbookRepository, InMemoryOrderRepository
from tests.support_download import (
    InMemoryDownloadRepository,
    InMemoryStorageBackend,
    build_order,
    build_pdf_bytes,
)
from tests.support_order import seed_ebook

PASSWORD = "Password123!"


async def login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200
    return str(response.json()["access_token"])


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_order(repository: InMemoryOrderRepository, order: Order) -> None:
    repository.orders[order.id] = order
    repository._reindex()


def token_from_url(url: str) -> str:
    return url.rsplit("/", 1)[-1]


async def prepare_paid_order(
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    storage: InMemoryStorageBackend,
    *,
    email: str = "buyer@example.com",
    name: str = "Acheteur Test",
    status: OrderStatus = OrderStatus.PAID,
    pdf: bytes | None = None,
) -> tuple[Order, Ebook, bytes]:
    ebook = await seed_ebook(ebook_repository)
    source = pdf if pdf is not None else build_pdf_bytes()
    source_key = f"pdfs/{uuid4().hex}.pdf"
    storage.files[source_key] = source
    ebook.pdf_storage_key = source_key
    order = build_order(ebook, email=email, name=name, status=status)
    register_order(order_repository, order)
    return order, ebook, source


async def test_watermark_visible_and_invisible_extractable(
    watermark_service: WatermarkService,
) -> None:
    watermark_id = "0123456789abcdef0123456789abcdef"
    context = WatermarkContext(
        watermark_id=watermark_id,
        buyer_name="Alice Martin",
        buyer_email="al***@example.com",
        order_reference="abcd1234",
        ebook_title="Guide Prebook",
    )

    watermarked = await watermark_service.create_watermarked_pdf(
        build_pdf_bytes(),
        context,
    )

    text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(watermarked)).pages)
    assert "Licence personnelle" in text
    assert "Alice Martin" in text
    assert "al***@example.com" in text
    assert "abcd1234" in text
    assert f"PBWM:{watermark_id}" in text
    assert await watermark_service.trace_watermark_id(watermarked) == watermark_id

    with pikepdf.open(io.BytesIO(watermarked)) as pdf:
        assert watermark_id in str(pdf.docinfo.get("/Keywords"))
        with pdf.open_metadata() as metadata:
            assert watermark_id in str(metadata.get("pdf:Keywords"))


async def test_two_purchases_produce_different_files(
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
    download_repository: InMemoryDownloadRepository,
) -> None:
    first, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
        email="first@example.com",
        name="Premier",
    )
    second, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
        email="second@example.com",
        name="Second",
    )

    await fulfillment_service.fulfill(first.id)
    await fulfillment_service.fulfill(second.id)

    first_file = download_repository.watermarked_files[first.id]
    second_file = download_repository.watermarked_files[second.id]
    assert first_file.watermark_id != second_file.watermark_id
    assert first_file.storage_key != second_file.storage_key
    assert (
        download_storage.files[first_file.storage_key]
        != download_storage.files[second_file.storage_key]
    )


async def test_trace_after_metadata_removed(
    watermark_service: WatermarkService,
) -> None:
    watermark_id = "fedcba9876543210fedcba9876543210"
    watermarked = await watermark_service.create_watermarked_pdf(
        build_pdf_bytes(),
        WatermarkContext(
            watermark_id=watermark_id,
            buyer_name="Bob",
            buyer_email="bo***@example.com",
            order_reference="deadbeef",
            ebook_title="Guide",
        ),
    )

    reader = PdfReader(io.BytesIO(watermarked))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    stripped = io.BytesIO()
    writer.write(stripped)

    assert await watermark_service.trace_watermark_id(stripped.getvalue()) == watermark_id


async def test_fulfill_order_is_idempotent(
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
    download_repository: InMemoryDownloadRepository,
    email_sender: FakeEmailSender,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )

    assert await fulfillment_service.fulfill(order.id) is True
    assert await fulfillment_service.fulfill(order.id) is False

    assert order.fulfillment_status is FulfillmentStatus.DONE
    assert len(download_repository.watermarked_files) == 1
    assert len(download_repository.tokens) == 1
    assert len(email_sender.messages) == 1


@pytest.mark.parametrize("status", [OrderStatus.MANUAL_REVIEW, OrderStatus.REFUNDED])
async def test_fulfill_order_never_runs_for_manual_review_or_refunded(
    status: OrderStatus,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
    download_repository: InMemoryDownloadRepository,
    email_sender: FakeEmailSender,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
        status=status,
    )

    assert await fulfillment_service.fulfill(order.id) is False
    assert download_repository.watermarked_files == {}
    assert download_repository.tokens == {}
    assert email_sender.messages == []


async def test_fulfill_failure_is_marked_and_audited(
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
    repository: InMemoryAdminRepository,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.mark_failed(order.id, "WatermarkError")

    assert order.fulfillment_status is FulfillmentStatus.FAILED
    assert any(
        log.action is AdminAuditAction.ORDER_FULFILLMENT_FAILED for log in repository.audit_logs
    )


async def test_expired_token_is_rejected(
    download_service: DownloadService,
    token_service: DeliveryTokenService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    token = await token_service.issue_token(order.id)
    record = list(download_repository.tokens.values())[-1]
    record.expires_at = datetime.now(UTC) - timedelta(minutes=1)

    with pytest.raises(NotFoundError):
        await download_service.request_download(token, "127.0.0.1", "pytest")


async def test_download_requests_are_rate_limited_by_ip(
    download_service: DownloadService,
) -> None:
    for _ in range(30):
        with pytest.raises(NotFoundError):
            await download_service.request_download("invalid-token", "203.0.113.10", "pytest")

    with pytest.raises(TooManyRequestsError):
        await download_service.request_download("invalid-token", "203.0.113.10", "pytest")


async def test_token_at_max_downloads_is_rejected(
    download_service: DownloadService,
    token_service: DeliveryTokenService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
    fulfillment_service: FulfillmentService,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    issued = await token_service.issue_token(order.id)
    record = list(download_repository.tokens.values())[-1]
    record.download_count = record.max_downloads

    with pytest.raises(NotFoundError):
        await download_service.request_download(issued, "127.0.0.1", "pytest")


async def test_simultaneous_last_download(
    download_service: DownloadService,
    token_service: DeliveryTokenService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    fulfillment_service: FulfillmentService,
    download_repository: InMemoryDownloadRepository,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    token = await token_service.issue_token(order.id)
    record = list(download_repository.tokens.values())[-1]
    record.max_downloads = 1
    record.download_count = 0

    results = await asyncio.gather(
        *(
            download_service.request_download(token, f"10.0.0.{index}", "pytest")
            for index in range(5)
        ),
        return_exceptions=True,
    )

    successes = [result for result in results if not isinstance(result, Exception)]
    failures = [result for result in results if isinstance(result, NotFoundError)]
    assert len(successes) == 1
    assert len(failures) == 4


async def test_download_http_streams_watermarked_file(
    download_client: AsyncClient,
    fulfillment_service: FulfillmentService,
    token_service: DeliveryTokenService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
    email_sender: FakeEmailSender,
) -> None:
    order, ebook, source = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    token = token_from_url(email_sender.messages[-1].download_url)
    watermarked_key = download_repository.watermarked_files[order.id].storage_key

    response = await download_client.get(f"/api/v1/downloads/{token}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "no-store"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content != source
    text = "\n".join(
        page.extract_text() or "" for page in PdfReader(io.BytesIO(response.content)).pages
    )
    assert "Licence personnelle" in text
    assert watermarked_key != ebook.pdf_storage_key
    assert response.content == download_storage.files[watermarked_key]


async def test_resend_generic_response_and_new_token(
    download_client: AsyncClient,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    email_sender: FakeEmailSender,
    download_repository: InMemoryDownloadRepository,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    old_token = token_from_url(email_sender.messages[-1].download_url)

    unknown = await download_client.post(
        "/api/v1/downloads/resend",
        json={"order_public_id": str(uuid4()), "email": "unknown@example.com"},
    )
    mismatch = await download_client.post(
        "/api/v1/downloads/resend",
        json={"order_public_id": str(order.id), "email": "wrong@example.com"},
    )
    accepted = await download_client.post(
        "/api/v1/downloads/resend",
        json={"order_public_id": str(order.id), "email": order.buyer_email},
    )

    assert unknown.status_code == 200
    assert mismatch.status_code == 200
    assert accepted.status_code == 200
    assert unknown.json() == mismatch.json() == accepted.json()
    assert len(email_sender.messages) == 2
    new_token = token_from_url(email_sender.messages[-1].download_url)
    assert new_token != old_token
    assert len(download_repository.tokens) == 2
    revoked = [
        token for token in download_repository.tokens.values() if token.revoked_at is not None
    ]
    assert len(revoked) == 1


async def test_refund_revokes_download_tokens(
    download_service: DownloadService,
    order_service: OrderService,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
    email_sender: FakeEmailSender,
) -> None:
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    token = token_from_url(email_sender.messages[-1].download_url)

    await order_service.admin_refund_order(uuid4(), order.id, None)

    assert order.status is OrderStatus.REFUNDED
    assert order.id in order_repository.revoked_order_ids
    assert all(token.revoked_at is not None for token in download_repository.tokens.values())
    with pytest.raises(NotFoundError):
        await download_service.request_download(token, "127.0.0.1", "pytest")


async def test_admin_download_endpoints_require_admin(
    download_client: AsyncClient,
    repository: InMemoryAdminRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    await seed_user(repository, "admin@example.com", UserRole.ADMIN)
    admin_token = await login(download_client, "admin@example.com")
    order_id = uuid4()

    anonymous = await download_client.get(f"/api/v1/admin/orders/{order_id}/downloads")
    authorized = await download_client.get(
        f"/api/v1/admin/orders/{order_id}/downloads",
        headers=auth_header(admin_token),
    )

    assert anonymous.status_code == 401
    assert authorized.status_code == 404
    assert order_repository is not None


async def test_admin_trace_returns_order(
    download_client: AsyncClient,
    repository: InMemoryAdminRepository,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
) -> None:
    await seed_user(repository, "admin@example.com", UserRole.ADMIN)
    admin_token = await login(download_client, "admin@example.com")
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    watermarked = download_repository.watermarked_files[order.id]
    content = download_storage.files[watermarked.storage_key]

    response = await download_client.post(
        "/api/v1/admin/watermarks/trace",
        headers=auth_header(admin_token),
        files={"file": ("suspect.pdf", content, "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["found"] is True
    assert body["order_id"] == str(order.id)
    assert body["buyer_email"] == order.buyer_email
    assert any(log.action is AdminAuditAction.WATERMARK_TRACED for log in repository.audit_logs)


async def test_admin_regenerate_and_revoke(
    download_client: AsyncClient,
    repository: InMemoryAdminRepository,
    fulfillment_service: FulfillmentService,
    ebook_repository: InMemoryEbookRepository,
    order_repository: InMemoryOrderRepository,
    download_storage: InMemoryStorageBackend,
    download_repository: InMemoryDownloadRepository,
    email_sender: FakeEmailSender,
) -> None:
    await seed_user(repository, "admin@example.com", UserRole.ADMIN)
    admin_token = await login(download_client, "admin@example.com")
    order, _, _ = await prepare_paid_order(
        ebook_repository,
        order_repository,
        download_storage,
    )
    await fulfillment_service.fulfill(order.id)
    old_file = download_repository.watermarked_files[order.id]

    regenerated = await download_client.post(
        f"/api/v1/admin/orders/{order.id}/regenerate",
        headers=auth_header(admin_token),
    )
    revoked = await download_client.post(
        f"/api/v1/admin/orders/{order.id}/revoke",
        headers=auth_header(admin_token),
    )

    assert regenerated.status_code == 200
    assert revoked.status_code == 204
    assert old_file.storage_key in download_storage.deleted
    assert len(email_sender.messages) == 2
    assert all(token.revoked_at is not None for token in download_repository.tokens.values())
    assert any(
        log.action is AdminAuditAction.DOWNLOAD_TOKEN_REGENERATED for log in repository.audit_logs
    )
    assert any(
        log.action is AdminAuditAction.DOWNLOAD_TOKENS_REVOKED for log in repository.audit_logs
    )
