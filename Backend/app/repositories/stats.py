from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import (
    case,
    delete,
    func,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.daily_stat import DailyStat
from app.models.ebook import Ebook
from app.models.enums import OrderStatus
from app.models.order import Order
from app.models.page_view import PageView

PAID_STATUSES = (OrderStatus.PAID, OrderStatus.REFUNDED)


@dataclass(frozen=True, slots=True)
class OrderTotals:
    orders_created: int = 0
    orders_paid: int = 0
    orders_refunded: int = 0
    revenue: int = 0
    refunded_amount: int = 0

    def __add__(self, other: "OrderTotals") -> "OrderTotals":
        return OrderTotals(
            orders_created=self.orders_created + other.orders_created,
            orders_paid=self.orders_paid + other.orders_paid,
            orders_refunded=self.orders_refunded + other.orders_refunded,
            revenue=self.revenue + other.revenue,
            refunded_amount=self.refunded_amount + other.refunded_amount,
        )


@dataclass(frozen=True, slots=True)
class PageViewTotals:
    page_views: int = 0
    unique_visitors: int = 0


@dataclass(frozen=True, slots=True)
class EbookPageViewTotals:
    ebook_id: UUID
    page_views: int
    unique_visitors: int


@dataclass(frozen=True, slots=True)
class EbookOrderTotals:
    ebook_id: UUID
    totals: OrderTotals


@dataclass(frozen=True, slots=True)
class PaymentMethodAggregate:
    payment_method: str
    status: OrderStatus
    orders: int
    amount: int
    fees: int


@dataclass(frozen=True, slots=True)
class DailyStatEbookRow:
    stat: DailyStat
    title: str
    slug: str


@dataclass(frozen=True, slots=True)
class ExportOrderRow:
    public_id: UUID
    created_at: datetime
    paid_at: datetime | None
    buyer_email: str
    buyer_name: str
    ebook_title: str
    amount: int
    currency: str
    status: OrderStatus
    payment_method_used: str | None
    net_amount: int | None


class StatsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def bulk_insert_page_views(self, events: list[dict[str, Any]]) -> None:
        if not events:
            return
        await self._session.execute(insert(PageView).values(events))

    async def delete_page_views_before(self, cutoff: datetime) -> int:
        result = cast(
            CursorResult[Any],
            await self._session.execute(delete(PageView).where(PageView.created_at < cutoff)),
        )
        return int(result.rowcount or 0)

    async def page_view_totals(self, start: datetime, end: datetime) -> PageViewTotals:
        statement = select(
            func.count(PageView.id),
            func.count(func.distinct(PageView.visitor_hash)),
        ).where(PageView.created_at >= start, PageView.created_at < end)
        row = (await self._session.execute(statement)).one()
        return PageViewTotals(page_views=int(row[0] or 0), unique_visitors=int(row[1] or 0))

    async def count_page_views_matching(
        self,
        start: datetime,
        end: datetime,
        prefix: str,
    ) -> int:
        statement = select(func.count(PageView.id)).where(
            PageView.created_at >= start,
            PageView.created_at < end,
            or_(
                PageView.path == prefix,
                PageView.path.like(f"{prefix}/%"),
            ),
        )
        return int(await self._session.scalar(statement) or 0)

    async def page_view_totals_by_ebook(
        self,
        start: datetime,
        end: datetime,
    ) -> list[EbookPageViewTotals]:
        statement = (
            select(
                Ebook.id,
                func.count(PageView.id),
                func.count(func.distinct(PageView.visitor_hash)),
            )
            .select_from(PageView)
            .join(
                Ebook,
                or_(
                    PageView.path == func.concat("/ebooks/", Ebook.slug),
                    PageView.path.like(func.concat("/ebooks/", Ebook.slug, "/%")),
                ),
            )
            .where(PageView.created_at >= start, PageView.created_at < end)
            .group_by(Ebook.id)
        )
        rows = (await self._session.execute(statement)).all()
        return [
            EbookPageViewTotals(
                ebook_id=row[0],
                page_views=int(row[1] or 0),
                unique_visitors=int(row[2] or 0),
            )
            for row in rows
        ]

    async def top_pages(
        self,
        start: datetime,
        end: datetime,
        limit: int,
    ) -> list[tuple[str, int]]:
        statement = (
            select(PageView.path, func.count(PageView.id))
            .where(PageView.created_at >= start, PageView.created_at < end)
            .group_by(PageView.path)
            .order_by(func.count(PageView.id).desc(), PageView.path.asc())
            .limit(limit)
        )
        rows = (await self._session.execute(statement)).all()
        return [(str(row[0]), int(row[1])) for row in rows]

    async def top_referrers(
        self,
        start: datetime,
        end: datetime,
        limit: int,
    ) -> list[tuple[str, int]]:
        referrer = func.coalesce(PageView.referrer, "direct")
        statement = (
            select(referrer, func.count(PageView.id))
            .where(PageView.created_at >= start, PageView.created_at < end)
            .group_by(referrer)
            .order_by(func.count(PageView.id).desc(), referrer.asc())
            .limit(limit)
        )
        rows = (await self._session.execute(statement)).all()
        return [(str(row[0]), int(row[1])) for row in rows]

    async def order_totals(self, start: datetime, end: datetime) -> OrderTotals:
        created = int(
            await self._session.scalar(
                select(func.count(Order.id)).where(
                    Order.created_at >= start,
                    Order.created_at < end,
                )
            )
            or 0
        )
        statement = select(
            func.count(Order.id),
            func.count(case((Order.status == OrderStatus.REFUNDED, 1))),
            func.coalesce(func.sum(Order.amount), 0),
            func.coalesce(
                func.sum(case((Order.status == OrderStatus.REFUNDED, Order.amount), else_=0)),
                0,
            ),
        ).where(
            Order.paid_at >= start,
            Order.paid_at < end,
            Order.status.in_(PAID_STATUSES),
        )
        row = (await self._session.execute(statement)).one()
        return OrderTotals(
            orders_created=created,
            orders_paid=int(row[0] or 0),
            orders_refunded=int(row[1] or 0),
            revenue=int(row[2] or 0),
            refunded_amount=int(row[3] or 0),
        )

    async def order_totals_by_ebook(
        self,
        start: datetime,
        end: datetime,
    ) -> list[EbookOrderTotals]:
        created_statement = (
            select(Order.ebook_id, func.count(Order.id))
            .where(Order.created_at >= start, Order.created_at < end)
            .group_by(Order.ebook_id)
        )
        created_rows = (await self._session.execute(created_statement)).all()
        created = {row[0]: int(row[1] or 0) for row in created_rows}

        paid_statement = (
            select(
                Order.ebook_id,
                func.count(Order.id),
                func.count(case((Order.status == OrderStatus.REFUNDED, 1))),
                func.coalesce(func.sum(Order.amount), 0),
                func.coalesce(
                    func.sum(case((Order.status == OrderStatus.REFUNDED, Order.amount), else_=0)),
                    0,
                ),
            )
            .where(
                Order.paid_at >= start,
                Order.paid_at < end,
                Order.status.in_(PAID_STATUSES),
            )
            .group_by(Order.ebook_id)
        )
        paid_rows = (await self._session.execute(paid_statement)).all()
        paid = {
            row[0]: (
                int(row[1] or 0),
                int(row[2] or 0),
                int(row[3] or 0),
                int(row[4] or 0),
            )
            for row in paid_rows
        }
        ebook_ids = set(created) | set(paid)
        results: list[EbookOrderTotals] = []
        for ebook_id in ebook_ids:
            paid_values = paid.get(ebook_id, (0, 0, 0, 0))
            results.append(
                EbookOrderTotals(
                    ebook_id=ebook_id,
                    totals=OrderTotals(
                        orders_created=created.get(ebook_id, 0),
                        orders_paid=paid_values[0],
                        orders_refunded=paid_values[1],
                        revenue=paid_values[2],
                        refunded_amount=paid_values[3],
                    ),
                )
            )
        return results

    async def payment_method_aggregates(
        self,
        start: datetime,
        end: datetime,
    ) -> list[PaymentMethodAggregate]:
        method = func.coalesce(Order.payment_method_used, "unknown")
        statement = (
            select(
                method,
                Order.status,
                func.count(Order.id),
                func.coalesce(func.sum(Order.amount), 0),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                Order.net_amount.is_not(None),
                                Order.amount - Order.net_amount,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ),
            )
            .where(Order.created_at >= start, Order.created_at < end)
            .group_by(method, Order.status)
        )
        rows = (await self._session.execute(statement)).all()
        return [
            PaymentMethodAggregate(
                payment_method=str(row[0]),
                status=row[1],
                orders=int(row[2] or 0),
                amount=int(row[3] or 0),
                fees=int(row[4] or 0),
            )
            for row in rows
        ]

    async def list_daily_stats(self, start: date, end: date) -> list[DailyStat]:
        statement = (
            select(DailyStat)
            .where(
                DailyStat.ebook_id.is_(None),
                DailyStat.date >= start,
                DailyStat.date <= end,
            )
            .order_by(DailyStat.date.asc())
        )
        result = await self._session.scalars(statement)
        return list(result)

    async def ebook_labels(self, ebook_ids: list[UUID]) -> dict[UUID, tuple[str, str]]:
        if not ebook_ids:
            return {}
        statement = select(Ebook.id, Ebook.title, Ebook.slug).where(Ebook.id.in_(ebook_ids))
        rows = (await self._session.execute(statement)).all()
        return {row[0]: (str(row[1]), str(row[2])) for row in rows}

    async def list_daily_stats_by_ebook(
        self,
        start: date,
        end: date,
    ) -> list[DailyStatEbookRow]:
        statement = (
            select(DailyStat, Ebook.title, Ebook.slug)
            .join(Ebook, DailyStat.ebook_id == Ebook.id)
            .where(
                DailyStat.ebook_id.is_not(None),
                DailyStat.date >= start,
                DailyStat.date <= end,
            )
            .order_by(DailyStat.date.asc())
        )
        rows = (await self._session.execute(statement)).all()
        return [DailyStatEbookRow(stat=row[0], title=str(row[1]), slug=str(row[2])) for row in rows]

    async def upsert_daily_stats(self, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        statement = insert(DailyStat).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[DailyStat.date, DailyStat.ebook_id],
            set_={
                "page_views": statement.excluded.page_views,
                "unique_visitors": statement.excluded.unique_visitors,
                "orders_created": statement.excluded.orders_created,
                "orders_paid": statement.excluded.orders_paid,
                "orders_refunded": statement.excluded.orders_refunded,
                "revenue": statement.excluded.revenue,
                "refunded_amount": statement.excluded.refunded_amount,
                "updated_at": func.now(),
            },
        )
        await self._session.execute(statement)

    async def stream_orders_for_export(
        self,
        start: datetime,
        end: datetime,
        batch_size: int,
    ) -> AsyncIterator[ExportOrderRow]:
        statement = (
            select(
                Order.id,
                Order.created_at,
                Order.paid_at,
                Order.buyer_email,
                Order.buyer_name,
                Ebook.title,
                Order.amount,
                Order.currency,
                Order.status,
                Order.payment_method_used,
                Order.net_amount,
            )
            .join(Ebook, Order.ebook_id == Ebook.id)
            .where(Order.created_at >= start, Order.created_at < end)
            .order_by(Order.created_at.asc(), Order.id.asc())
            .execution_options(yield_per=batch_size)
        )
        result = await self._session.stream(statement)
        try:
            async for row in result:
                values = row._mapping
                yield ExportOrderRow(
                    public_id=values["id"],
                    created_at=values["created_at"],
                    paid_at=values["paid_at"],
                    buyer_email=str(values["buyer_email"]),
                    buyer_name=str(values["buyer_name"]),
                    ebook_title=str(values["title"]),
                    amount=int(values["amount"]),
                    currency=str(values["currency"]),
                    status=values["status"],
                    payment_method_used=values["payment_method_used"],
                    net_amount=(
                        int(values["net_amount"]) if values["net_amount"] is not None else None
                    ),
                )
        finally:
            await result.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
