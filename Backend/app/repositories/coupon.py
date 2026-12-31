from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.coupon import Coupon
from app.models.ebook import Ebook
from app.models.enums import OrderStatus
from app.models.order import Order


@dataclass(frozen=True, slots=True)
class CouponAdminRow:
    coupon: Coupon
    ebook_title: str | None


class CouponRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, coupon_id: UUID, for_update: bool = False) -> Coupon | None:
        statement = select(Coupon).where(Coupon.id == coupon_id)
        if for_update:
            statement = statement.with_for_update()
        return await self._session.scalar(statement)

    async def get_by_code(self, code: str, for_update: bool = False) -> Coupon | None:
        statement = select(Coupon).where(Coupon.code == code)
        if for_update:
            statement = statement.with_for_update()
        return await self._session.scalar(statement)

    async def list_admin(self, offset: int, limit: int) -> list[CouponAdminRow]:
        statement = (
            select(Coupon, Ebook.title)
            .outerjoin(Ebook, Coupon.ebook_id == Ebook.id)
            .order_by(Coupon.created_at.desc(), Coupon.id.desc())
            .offset(offset)
            .limit(limit)
        )
        rows = (await self._session.execute(statement)).all()
        return [CouponAdminRow(coupon=row[0], ebook_title=row[1]) for row in rows]

    async def count_admin(self) -> int:
        statement = select(func.count()).select_from(Coupon)
        return int(await self._session.scalar(statement) or 0)

    async def count_active_uses(self, coupon_id: UUID, now: datetime) -> int:
        statement = (
            select(func.count())
            .select_from(Order)
            .where(
                Order.coupon_id == coupon_id,
                or_(
                    Order.status == OrderStatus.PAID,
                    (
                        (Order.status == OrderStatus.PENDING)
                        & (Order.payment_expires_at.is_(None) | (Order.payment_expires_at > now))
                    ),
                ),
            )
        )
        return int(await self._session.scalar(statement) or 0)

    async def count_active_uses_by_coupons(
        self,
        coupon_ids: list[UUID],
        now: datetime,
    ) -> dict[UUID, int]:
        if not coupon_ids:
            return {}
        statement = (
            select(Order.coupon_id, func.count())
            .where(
                Order.coupon_id.in_(coupon_ids),
                or_(
                    Order.status == OrderStatus.PAID,
                    (
                        (Order.status == OrderStatus.PENDING)
                        & (Order.payment_expires_at.is_(None) | (Order.payment_expires_at > now))
                    ),
                ),
            )
            .group_by(Order.coupon_id)
        )
        rows = (await self._session.execute(statement)).all()
        return {row[0]: int(row[1]) for row in rows if row[0] is not None}

    async def exists_orders(self, coupon_id: UUID) -> bool:
        statement = select(Order.id).where(Order.coupon_id == coupon_id).limit(1)
        return await self._session.scalar(statement) is not None

    async def create(self, coupon: Coupon) -> Coupon:
        self._session.add(coupon)
        await self._session.flush()
        await self._session.refresh(coupon)
        return coupon

    async def delete(self, coupon: Coupon) -> None:
        await self._session.delete(coupon)
        await self._session.flush()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
