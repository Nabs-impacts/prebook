from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.models.coupon import Coupon
from app.models.ebook import Ebook
from app.models.enums import OrderStatus
from app.repositories.coupon import CouponAdminRow


class InMemoryCouponRepository:
    def __init__(
        self,
        ebook_lookup: Callable[[UUID], Ebook | None] | None = None,
        orders_lookup: Callable[[], list] | None = None,
    ) -> None:
        self.coupons: dict[UUID, Coupon] = {}
        self.ebook_lookup = ebook_lookup
        self.orders_lookup = orders_lookup or (lambda: [])

    async def get_by_id(self, coupon_id: UUID, for_update: bool = False) -> Coupon | None:
        return self.coupons.get(coupon_id)

    async def get_by_code(self, code: str, for_update: bool = False) -> Coupon | None:
        normalized = code.strip().upper()
        for coupon in self.coupons.values():
            if coupon.code.strip().upper() == normalized:
                return coupon
        return None

    async def list_admin(self, offset: int, limit: int) -> list[CouponAdminRow]:
        coupons = sorted(
            self.coupons.values(),
            key=lambda coupon: (coupon.created_at, coupon.id),
            reverse=True,
        )
        rows = []
        for coupon in coupons[offset : offset + limit]:
            ebook = (
                self.ebook_lookup(coupon.ebook_id)
                if self.ebook_lookup and coupon.ebook_id
                else None
            )
            rows.append(
                CouponAdminRow(
                    coupon=coupon,
                    ebook_title=ebook.title if ebook is not None else None,
                )
            )
        return rows

    async def count_admin(self) -> int:
        return len(self.coupons)

    async def count_active_uses(self, coupon_id: UUID, now: datetime) -> int:
        total = 0
        for order in self.orders_lookup():
            if order.coupon_id != coupon_id:
                continue
            if order.status is OrderStatus.PAID or (
                order.status is OrderStatus.PENDING
                and (order.payment_expires_at is None or order.payment_expires_at > now)
            ):
                total += 1
        return total

    async def count_active_uses_by_coupons(
        self,
        coupon_ids: list[UUID],
        now: datetime,
    ) -> dict[UUID, int]:
        return {coupon_id: await self.count_active_uses(coupon_id, now) for coupon_id in coupon_ids}

    async def exists_orders(self, coupon_id: UUID) -> bool:
        return any(order.coupon_id == coupon_id for order in self.orders_lookup())

    async def create(self, coupon: Coupon) -> Coupon:
        coupon.id = uuid4()
        coupon.created_at = datetime.now(UTC)
        self.coupons[coupon.id] = coupon
        return coupon

    async def delete(self, coupon: Coupon) -> None:
        self.coupons.pop(coupon.id, None)

    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None
