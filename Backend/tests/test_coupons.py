from datetime import UTC, datetime, timedelta
from typing import Any

from app.models.enums import AdminAuditAction, UserRole
from app.services.coupon import COUPON_INVALID_MESSAGE
from httpx import AsyncClient

from tests.support import InMemoryAdminRepository, seed_user
from tests.support_catalog import InMemoryEbookRepository, InMemoryOrderRepository
from tests.support_coupon import InMemoryCouponRepository
from tests.support_order import order_payload, seed_ebook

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


async def admin_token(client: AsyncClient, repository: InMemoryAdminRepository) -> str:
    await seed_user(repository, "admin@example.com", UserRole.ADMIN)
    return await login(client, "admin@example.com")


def coupon_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "code": "promo10",
        "type": "percent",
        "value": 10,
    }
    payload.update(overrides)
    return payload


async def test_percent_coupon_discounts_order_and_validate(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    repository: InMemoryAdminRepository,
) -> None:
    ebook = await seed_ebook(ebook_repository, price=7500)
    token = await admin_token(order_client, repository)
    created = await order_client.post(
        "/api/v1/admin/coupons",
        headers=auth_header(token),
        json=coupon_payload(),
    )
    assert created.status_code == 201
    assert created.json()["code"] == "PROMO10"

    validation = await order_client.post(
        "/api/v1/coupons/validate",
        json={"ebook_slug": ebook.slug, "code": " promo10 "},
    )
    assert validation.status_code == 200
    assert validation.json() == {
        "code": "PROMO10",
        "original": 7500,
        "discount": 750,
        "total": 6750,
        "original_amount": 7500,
        "discount_amount": 750,
        "currency": "XOF",
    }

    payload = order_payload()
    payload["coupon_code"] = "promo10"
    response = await order_client.post("/api/v1/orders", json=payload)
    assert response.status_code == 201
    body = response.json()
    assert body["amount"] == 6750
    assert body["original_amount"] == 7500
    assert body["discount_amount"] == 750
    assert body["coupon_code"] == "PROMO10"
    assert body["provider"] == "fake"

    listed = await order_client.get(
        "/api/v1/admin/coupons",
        headers=auth_header(token),
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["uses_count"] == 1


async def test_fixed_coupon_covering_price_creates_free_order(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    repository: InMemoryAdminRepository,
) -> None:
    await seed_ebook(ebook_repository, price=5000)
    token = await admin_token(order_client, repository)
    created = await order_client.post(
        "/api/v1/admin/coupons",
        headers=auth_header(token),
        json=coupon_payload(code="free100", type="fixed", value=6000),
    )
    assert created.status_code == 201
    payload = order_payload()
    payload.pop("buyer_phone")
    payload["coupon_code"] = "free100"

    response = await order_client.post("/api/v1/orders", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "paid"
    assert body["provider"] == "free"
    assert body["amount"] == 0
    assert body["original_amount"] == 5000
    assert body["discount_amount"] == 5000
    assert body["coupon_code"] == "FREE100"


async def test_expired_coupon_is_rejected(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    repository: InMemoryAdminRepository,
) -> None:
    ebook = await seed_ebook(ebook_repository, price=5000)
    token = await admin_token(order_client, repository)
    expired = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    created = await order_client.post(
        "/api/v1/admin/coupons",
        headers=auth_header(token),
        json=coupon_payload(expires_at=expired),
    )
    assert created.status_code == 201

    validation = await order_client.post(
        "/api/v1/coupons/validate",
        json={"ebook_slug": ebook.slug, "code": "promo10"},
    )
    assert validation.status_code == 400
    assert validation.json()["error"]["message"] == COUPON_INVALID_MESSAGE

    payload = order_payload()
    payload["coupon_code"] = "promo10"
    response = await order_client.post("/api/v1/orders", json=payload)
    assert response.status_code == 400
    assert response.json()["error"]["message"] == COUPON_INVALID_MESSAGE


async def test_coupon_max_uses_blocks_next_order(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    repository: InMemoryAdminRepository,
    coupon_repository: InMemoryCouponRepository,
) -> None:
    await seed_ebook(ebook_repository, price=5000)
    token = await admin_token(order_client, repository)
    created = await order_client.post(
        "/api/v1/admin/coupons",
        headers=auth_header(token),
        json=coupon_payload(max_uses=1),
    )
    assert created.status_code == 201

    first_payload = order_payload(email="first@example.com")
    first_payload["coupon_code"] = "promo10"
    first = await order_client.post("/api/v1/orders", json=first_payload)
    assert first.status_code == 201

    second_payload = order_payload(email="second@example.com")
    second_payload["coupon_code"] = "promo10"
    second = await order_client.post("/api/v1/orders", json=second_payload)
    assert second.status_code == 400
    assert second.json()["error"]["message"] == COUPON_INVALID_MESSAGE
    assert len(coupon_repository.coupons) == 1


async def test_coupon_validation_is_rate_limited(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
) -> None:
    ebook = await seed_ebook(ebook_repository, price=5000)
    for _ in range(10):
        response = await order_client.post(
            "/api/v1/coupons/validate",
            json={"ebook_slug": ebook.slug, "code": "absent"},
        )
        assert response.status_code == 400
    limited = await order_client.post(
        "/api/v1/coupons/validate",
        json={"ebook_slug": ebook.slug, "code": "absent"},
    )
    assert limited.status_code == 429


async def test_delete_used_coupon_deactivates_and_audits(
    order_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
    repository: InMemoryAdminRepository,
    order_repository: InMemoryOrderRepository,
) -> None:
    await seed_ebook(ebook_repository, price=5000)
    token = await admin_token(order_client, repository)
    created = await order_client.post(
        "/api/v1/admin/coupons",
        headers=auth_header(token),
        json=coupon_payload(code="total", type="percent", value=100),
    )
    coupon_id = created.json()["id"]
    payload = order_payload()
    payload.pop("buyer_phone")
    payload["coupon_code"] = "total"
    order = await order_client.post("/api/v1/orders", json=payload)
    assert order.status_code == 201
    assert order.json()["amount"] == 0

    deleted = await order_client.delete(
        f"/api/v1/admin/coupons/{coupon_id}",
        headers=auth_header(token),
    )
    assert deleted.status_code == 204
    fetched = await order_client.get(
        f"/api/v1/admin/coupons/{coupon_id}",
        headers=auth_header(token),
    )
    assert fetched.status_code == 200
    assert fetched.json()["is_active"] is False
    assert any(log.action is AdminAuditAction.COUPON_DELETED for log in repository.audit_logs)
    assert any(log.action is AdminAuditAction.COUPON_CREATED for log in repository.audit_logs)
    assert len(order_repository.orders) == 1
