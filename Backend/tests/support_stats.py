from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from app.models.daily_stat import DailyStat
from app.models.enums import OrderStatus
from app.repositories.stats import (
    DailyStatEbookRow,
    EbookOrderTotals,
    EbookPageViewTotals,
    ExportOrderRow,
    OrderTotals,
    PageViewTotals,
    PaymentMethodAggregate,
)

PAID_STATUSES = (OrderStatus.PAID, OrderStatus.REFUNDED)


def event_time(event: dict[str, Any]) -> datetime:
    value = event["created_at"]
    assert isinstance(value, datetime)
    return value


@dataclass(slots=True)
class FakeOrder:
    id: UUID
    ebook_id: UUID
    amount: int
    status: OrderStatus
    created_at: datetime
    paid_at: datetime | None
    buyer_email: str = "buyer@example.com"
    buyer_name: str = "Acheteur"
    currency: str = "XOF"
    payment_method_used: str | None = None
    net_amount: int | None = None


class InMemoryStatsRepository:
    def __init__(self) -> None:
        self.page_views: list[dict[str, Any]] = []
        self.daily: dict[tuple[date, UUID | None], dict[str, Any]] = {}
        self.orders: list[FakeOrder] = []
        self.ebooks: dict[UUID, tuple[str, str]] = {}
        self.list_daily_stats_calls = 0
        self.page_view_totals_calls = 0
        self.commits = 0

    async def bulk_insert_page_views(self, events: list[dict[str, Any]]) -> None:
        self.page_views.extend(events)

    async def delete_page_views_before(self, cutoff: datetime) -> int:
        before = len(self.page_views)
        self.page_views = [event for event in self.page_views if event_time(event) >= cutoff]
        return before - len(self.page_views)

    async def page_view_totals(self, start: datetime, end: datetime) -> PageViewTotals:
        self.page_view_totals_calls += 1
        selected = [event for event in self.page_views if start <= event_time(event) < end]
        return PageViewTotals(
            page_views=len(selected),
            unique_visitors=len({str(event["visitor_hash"]) for event in selected}),
        )

    async def count_page_views_matching(
        self,
        start: datetime,
        end: datetime,
        prefix: str,
    ) -> int:
        return sum(
            1
            for event in self.page_views
            if start <= event_time(event) < end
            and (str(event["path"]) == prefix or str(event["path"]).startswith(f"{prefix}/"))
        )

    async def page_view_totals_by_ebook(
        self,
        start: datetime,
        end: datetime,
    ) -> list[EbookPageViewTotals]:
        results: list[EbookPageViewTotals] = []
        for ebook_id, (_, slug) in self.ebooks.items():
            selected = [
                event
                for event in self.page_views
                if start <= event_time(event) < end
                and str(event["path"]).startswith(f"/ebooks/{slug}")
            ]
            if selected:
                results.append(
                    EbookPageViewTotals(
                        ebook_id=ebook_id,
                        page_views=len(selected),
                        unique_visitors=len({str(event["visitor_hash"]) for event in selected}),
                    )
                )
        return results

    async def top_pages(
        self,
        start: datetime,
        end: datetime,
        limit: int,
    ) -> list[tuple[str, int]]:
        counts: dict[str, int] = {}
        for event in self.page_views:
            if start <= event_time(event) < end:
                path = str(event["path"])
                counts[path] = counts.get(path, 0) + 1
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return ordered[:limit]

    async def top_referrers(
        self,
        start: datetime,
        end: datetime,
        limit: int,
    ) -> list[tuple[str, int]]:
        counts: dict[str, int] = {}
        for event in self.page_views:
            if start <= event_time(event) < end:
                referrer = event.get("referrer")
                key = str(referrer) if referrer else "direct"
                counts[key] = counts.get(key, 0) + 1
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return ordered[:limit]

    async def order_totals(self, start: datetime, end: datetime) -> OrderTotals:
        return self._totals(self.orders, start, end)

    async def order_totals_by_ebook(
        self,
        start: datetime,
        end: datetime,
    ) -> list[EbookOrderTotals]:
        ebook_ids = {order.ebook_id for order in self.orders}
        results: list[EbookOrderTotals] = []
        for ebook_id in ebook_ids:
            orders = [order for order in self.orders if order.ebook_id == ebook_id]
            totals = self._totals(orders, start, end)
            if totals.orders_created or totals.orders_paid:
                results.append(EbookOrderTotals(ebook_id=ebook_id, totals=totals))
        return results

    async def payment_method_aggregates(
        self,
        start: datetime,
        end: datetime,
    ) -> list[PaymentMethodAggregate]:
        grouped: dict[tuple[str, OrderStatus], list[FakeOrder]] = {}
        for order in self.orders:
            if start <= order.created_at < end:
                method = order.payment_method_used or "unknown"
                grouped.setdefault((method, order.status), []).append(order)
        return [
            PaymentMethodAggregate(
                payment_method=method,
                status=status,
                orders=len(orders),
                amount=sum(order.amount for order in orders),
                fees=sum(
                    order.amount - order.net_amount
                    for order in orders
                    if order.net_amount is not None
                ),
            )
            for (method, status), orders in grouped.items()
        ]

    async def ebook_labels(self, ebook_ids: list[UUID]) -> dict[UUID, tuple[str, str]]:
        return {
            ebook_id: self.ebooks[ebook_id] for ebook_id in ebook_ids if ebook_id in self.ebooks
        }

    async def list_daily_stats(self, start: date, end: date) -> list[DailyStat]:
        self.list_daily_stats_calls += 1
        stats: list[DailyStat] = []
        for (day, ebook_id), values in sorted(
            self.daily.items(),
            key=lambda item: item[0][0],
        ):
            if ebook_id is not None or day < start or day > end:
                continue
            stats.append(
                DailyStat(
                    id=values["id"],
                    date=day,
                    ebook_id=None,
                    page_views=int(values["page_views"]),
                    unique_visitors=int(values["unique_visitors"]),
                    orders_created=int(values["orders_created"]),
                    orders_paid=int(values["orders_paid"]),
                    orders_refunded=int(values["orders_refunded"]),
                    revenue=int(values["revenue"]),
                    refunded_amount=int(values["refunded_amount"]),
                )
            )
        return stats

    async def list_daily_stats_by_ebook(
        self,
        start: date,
        end: date,
    ) -> list[DailyStatEbookRow]:
        rows: list[DailyStatEbookRow] = []
        for (day, ebook_id), values in sorted(
            self.daily.items(),
            key=lambda item: item[0][0],
        ):
            if ebook_id is None or day < start or day > end:
                continue
            title, slug = self.ebooks.get(ebook_id, ("", ""))
            rows.append(
                DailyStatEbookRow(
                    stat=DailyStat(
                        id=values["id"],
                        date=day,
                        ebook_id=ebook_id,
                        page_views=int(values["page_views"]),
                        unique_visitors=int(values["unique_visitors"]),
                        orders_created=int(values["orders_created"]),
                        orders_paid=int(values["orders_paid"]),
                        orders_refunded=int(values["orders_refunded"]),
                        revenue=int(values["revenue"]),
                        refunded_amount=int(values["refunded_amount"]),
                    ),
                    title=title,
                    slug=slug,
                )
            )
        return rows

    async def upsert_daily_stats(self, rows: list[dict[str, Any]]) -> None:
        for row in rows:
            row_date = row["date"]
            ebook_id = row["ebook_id"]
            assert isinstance(row_date, date)
            assert ebook_id is None or isinstance(ebook_id, UUID)
            existing = self.daily.get((row_date, ebook_id))
            stored = dict(row)
            if existing is not None:
                stored["id"] = existing["id"]
            self.daily[(row_date, ebook_id)] = stored

    async def stream_orders_for_export(
        self,
        start: datetime,
        end: datetime,
        batch_size: int,
    ) -> AsyncIterator[ExportOrderRow]:
        for order in sorted(self.orders, key=lambda item: item.created_at):
            if start <= order.created_at < end:
                title, _ = self.ebooks.get(order.ebook_id, ("", ""))
                yield ExportOrderRow(
                    public_id=order.id,
                    created_at=order.created_at,
                    paid_at=order.paid_at,
                    buyer_email=order.buyer_email,
                    buyer_name=order.buyer_name,
                    ebook_title=title,
                    amount=order.amount,
                    currency=order.currency,
                    status=order.status,
                    payment_method_used=order.payment_method_used,
                    net_amount=order.net_amount,
                )

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        return None

    def _totals(
        self,
        orders: list[FakeOrder],
        start: datetime,
        end: datetime,
    ) -> OrderTotals:
        created = sum(1 for order in orders if start <= order.created_at < end)
        paid = [
            order
            for order in orders
            if order.status in PAID_STATUSES
            and order.paid_at is not None
            and start <= order.paid_at < end
        ]
        refunded = [order for order in paid if order.status is OrderStatus.REFUNDED]
        return OrderTotals(
            orders_created=created,
            orders_paid=len(paid),
            orders_refunded=len(refunded),
            revenue=sum(order.amount for order in paid),
            refunded_amount=sum(order.amount for order in refunded),
        )
