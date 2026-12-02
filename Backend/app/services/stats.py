import csv
import io
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TypeVar
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from app.core.errors import BadRequestError
from app.models.daily_stat import DailyStat
from app.repositories.stats import StatsRepository
from app.repositories.stats_cache import StatsCacheRepository
from app.schemas.stats import (
    EbookStatItem,
    OverviewMetrics,
    PageStatItem,
    PaymentMethodStatItem,
    ReferrerStatItem,
    StatsEbooks,
    StatsFunnel,
    StatsOverview,
    StatsPages,
    StatsPayments,
    StatsReferrers,
    StatsTimeseries,
    TimeseriesPoint,
)
from app.services.stats_aggregation import day_bounds

METRICS = ("revenue", "orders", "visits", "visitors")
GRANULARITIES = ("day", "week", "month")
DEFAULT_PERIOD_DAYS = 30

T = TypeVar("T", bound=BaseModel)


@dataclass(slots=True)
class Metrics:
    page_views: int = 0
    unique_visitors: int = 0
    orders_created: int = 0
    orders_paid: int = 0
    orders_refunded: int = 0
    revenue: int = 0
    refunded_amount: int = 0

    def __add__(self, other: "Metrics") -> "Metrics":
        return Metrics(
            page_views=self.page_views + other.page_views,
            unique_visitors=self.unique_visitors + other.unique_visitors,
            orders_created=self.orders_created + other.orders_created,
            orders_paid=self.orders_paid + other.orders_paid,
            orders_refunded=self.orders_refunded + other.orders_refunded,
            revenue=self.revenue + other.revenue,
            refunded_amount=self.refunded_amount + other.refunded_amount,
        )

    @property
    def net_revenue(self) -> int:
        return self.revenue - self.refunded_amount

    @property
    def average_order_value(self) -> float:
        if self.orders_paid == 0:
            return 0.0
        return round(self.net_revenue / self.orders_paid, 2)

    @property
    def conversion_rate(self) -> float:
        if self.unique_visitors == 0:
            return 0.0
        return round(self.orders_paid / self.unique_visitors * 100, 2)


def _metrics_from_stat(stat: DailyStat) -> Metrics:
    return Metrics(
        page_views=stat.page_views,
        unique_visitors=stat.unique_visitors,
        orders_created=stat.orders_created,
        orders_paid=stat.orders_paid,
        orders_refunded=stat.orders_refunded,
        revenue=stat.revenue,
        refunded_amount=stat.refunded_amount,
    )


def _change(current: float, previous: float) -> float | None:
    if previous == 0:
        return None if current == 0 else 100.0
    return round((current - previous) / previous * 100, 2)


class StatsService:
    def __init__(
        self,
        repository: StatsRepository,
        cache: StatsCacheRepository,
        *,
        timezone: ZoneInfo,
        cache_ttl_seconds: int,
        max_range_days: int,
        export_batch_size: int,
    ) -> None:
        self._repository = repository
        self._cache = cache
        self._timezone = timezone
        self._cache_ttl_seconds = cache_ttl_seconds
        self._max_range_days = max_range_days
        self._export_batch_size = export_batch_size

    def resolve_period(
        self,
        from_date: date | None,
        to_date: date | None,
    ) -> tuple[date, date]:
        today = datetime.now(self._timezone).date()
        end = to_date or today
        start = from_date or end - timedelta(days=DEFAULT_PERIOD_DAYS - 1)
        if start > end:
            raise BadRequestError("La date de début doit précéder la date de fin.")
        if (end - start).days + 1 > self._max_range_days:
            raise BadRequestError("La période demandée est trop longue.")
        return start, end

    async def overview(self, from_date: date | None, to_date: date | None) -> StatsOverview:
        start, end = self.resolve_period(from_date, to_date)
        key = f"overview:{start.isoformat()}:{end.isoformat()}"

        async def build() -> StatsOverview:
            current = await self._metrics_for_range(start, end)
            duration = (end - start).days + 1
            previous_end = start - timedelta(days=1)
            previous_start = previous_end - timedelta(days=duration - 1)
            previous = await self._metrics_for_range(previous_start, previous_end)
            current_metrics = OverviewMetrics(
                revenue=current.net_revenue,
                orders_paid=current.orders_paid,
                average_order_value=current.average_order_value,
                page_views=current.page_views,
                unique_visitors=current.unique_visitors,
                conversion_rate=current.conversion_rate,
            )
            previous_metrics = OverviewMetrics(
                revenue=previous.net_revenue,
                orders_paid=previous.orders_paid,
                average_order_value=previous.average_order_value,
                page_views=previous.page_views,
                unique_visitors=previous.unique_visitors,
                conversion_rate=previous.conversion_rate,
            )
            return StatsOverview(
                from_date=start,
                to_date=end,
                revenue=current_metrics.revenue,
                orders_paid=current_metrics.orders_paid,
                average_order_value=current_metrics.average_order_value,
                page_views=current_metrics.page_views,
                unique_visitors=current_metrics.unique_visitors,
                conversion_rate=current_metrics.conversion_rate,
                previous_from=previous_start,
                previous_to=previous_end,
                previous=previous_metrics,
                comparison={
                    "revenue": _change(current_metrics.revenue, previous_metrics.revenue),
                    "orders_paid": _change(
                        current_metrics.orders_paid,
                        previous_metrics.orders_paid,
                    ),
                    "average_order_value": _change(
                        current_metrics.average_order_value,
                        previous_metrics.average_order_value,
                    ),
                    "page_views": _change(
                        current_metrics.page_views,
                        previous_metrics.page_views,
                    ),
                    "unique_visitors": _change(
                        current_metrics.unique_visitors,
                        previous_metrics.unique_visitors,
                    ),
                    "conversion_rate": _change(
                        current_metrics.conversion_rate,
                        previous_metrics.conversion_rate,
                    ),
                },
            )

        return await self._cached(key, StatsOverview, build)

    async def timeseries(
        self,
        metric: str,
        granularity: str,
        from_date: date | None,
        to_date: date | None,
    ) -> StatsTimeseries:
        if metric not in METRICS:
            raise BadRequestError("Métrique inconnue.")
        if granularity not in GRANULARITIES:
            raise BadRequestError("Granularité inconnue.")
        start, end = self.resolve_period(from_date, to_date)
        key = f"timeseries:{metric}:{granularity}:{start.isoformat()}:{end.isoformat()}"

        async def build() -> StatsTimeseries:
            days = await self._day_metrics(start, end)
            buckets: dict[date, int] = {}
            current = start
            while current <= end:
                bucket = self._bucket(current, granularity)
                buckets.setdefault(bucket, 0)
                buckets[bucket] += self._metric_value(days.get(current, Metrics()), metric)
                current += timedelta(days=1)
            return StatsTimeseries(
                from_date=start,
                to_date=end,
                metric=metric,
                granularity=granularity,
                points=[
                    TimeseriesPoint(period=bucket, value=value)
                    for bucket, value in sorted(buckets.items())
                ],
            )

        return await self._cached(key, StatsTimeseries, build)

    async def ebooks(self, from_date: date | None, to_date: date | None) -> StatsEbooks:
        start, end = self.resolve_period(from_date, to_date)
        key = f"ebooks:{start.isoformat()}:{end.isoformat()}"

        async def build() -> StatsEbooks:
            totals: dict[UUID, Metrics] = {}
            labels: dict[UUID, tuple[str, str]] = {}
            historical_end = min(end, datetime.now(self._timezone).date() - timedelta(days=1))
            if start <= historical_end:
                rows = await self._repository.list_daily_stats_by_ebook(start, historical_end)
                for row in rows:
                    if row.stat.ebook_id is None:
                        continue
                    labels[row.stat.ebook_id] = (row.title, row.slug)
                    totals[row.stat.ebook_id] = totals.get(
                        row.stat.ebook_id,
                        Metrics(),
                    ) + _metrics_from_stat(row.stat)
            today = datetime.now(self._timezone).date()
            if start <= today <= end:
                day_start, day_end = day_bounds(today, self._timezone)
                live_rows = await self._repository.order_totals_by_ebook(day_start, day_end)
                live_ids = [live_row.ebook_id for live_row in live_rows]
                labels.update(await self._repository.ebook_labels(live_ids))
                for live_row in live_rows:
                    metrics = totals.get(live_row.ebook_id, Metrics())
                    metrics = metrics + Metrics(
                        orders_created=live_row.totals.orders_created,
                        orders_paid=live_row.totals.orders_paid,
                        orders_refunded=live_row.totals.orders_refunded,
                        revenue=live_row.totals.revenue,
                        refunded_amount=live_row.totals.refunded_amount,
                    )
                    totals[live_row.ebook_id] = metrics
            items = [
                EbookStatItem(
                    ebook_id=ebook_id,
                    title=labels.get(ebook_id, ("", ""))[0],
                    slug=labels.get(ebook_id, ("", ""))[1],
                    orders_paid=metrics.orders_paid,
                    revenue=metrics.revenue,
                    refunded_amount=metrics.refunded_amount,
                    net_revenue=metrics.net_revenue,
                )
                for ebook_id, metrics in totals.items()
                if metrics.orders_created or metrics.orders_paid or metrics.revenue
            ]
            items.sort(key=lambda item: (item.net_revenue, item.orders_paid), reverse=True)
            return StatsEbooks(from_date=start, to_date=end, items=items)

        return await self._cached(key, StatsEbooks, build)

    async def pages(
        self,
        from_date: date | None,
        to_date: date | None,
        limit: int,
    ) -> StatsPages:
        start, end = self.resolve_period(from_date, to_date)
        key = f"pages:{start.isoformat()}:{end.isoformat()}:{limit}"

        async def build() -> StatsPages:
            bounds_start, _ = day_bounds(start, self._timezone)
            _, bounds_end = day_bounds(end, self._timezone)
            rows = await self._repository.top_pages(bounds_start, bounds_end, limit)
            return StatsPages(
                from_date=start,
                to_date=end,
                items=[PageStatItem(path=path, page_views=count) for path, count in rows],
            )

        return await self._cached(key, StatsPages, build)

    async def referrers(
        self,
        from_date: date | None,
        to_date: date | None,
        limit: int,
    ) -> StatsReferrers:
        start, end = self.resolve_period(from_date, to_date)
        key = f"referrers:{start.isoformat()}:{end.isoformat()}:{limit}"

        async def build() -> StatsReferrers:
            bounds_start, _ = day_bounds(start, self._timezone)
            _, bounds_end = day_bounds(end, self._timezone)
            rows = await self._repository.top_referrers(bounds_start, bounds_end, limit)
            return StatsReferrers(
                from_date=start,
                to_date=end,
                items=[
                    ReferrerStatItem(referrer=referrer, page_views=count)
                    for referrer, count in rows
                ],
            )

        return await self._cached(key, StatsReferrers, build)

    async def payments(self, from_date: date | None, to_date: date | None) -> StatsPayments:
        start, end = self.resolve_period(from_date, to_date)
        key = f"payments:{start.isoformat()}:{end.isoformat()}"

        async def build() -> StatsPayments:
            bounds_start, _ = day_bounds(start, self._timezone)
            _, bounds_end = day_bounds(end, self._timezone)
            aggregates = await self._repository.payment_method_aggregates(
                bounds_start,
                bounds_end,
            )
            grouped: dict[str, dict[str, int]] = {}
            for aggregate in aggregates:
                bucket = grouped.setdefault(
                    aggregate.payment_method,
                    {"total": 0, "successful": 0, "failed": 0, "fees": 0},
                )
                bucket["total"] += aggregate.orders
                if aggregate.status.value in ("paid", "refunded"):
                    bucket["successful"] += aggregate.orders
                    bucket["fees"] += aggregate.fees
                elif aggregate.status.value == "failed":
                    bucket["failed"] += aggregate.orders
            items: list[PaymentMethodStatItem] = []
            for method, values in grouped.items():
                resolved = values["successful"] + values["failed"]
                success_rate = round(values["successful"] / resolved * 100, 2) if resolved else 0.0
                failure_rate = round(values["failed"] / resolved * 100, 2) if resolved else 0.0
                items.append(
                    PaymentMethodStatItem(
                        payment_method=method,
                        total_orders=values["total"],
                        successful_orders=values["successful"],
                        failed_orders=values["failed"],
                        success_rate=success_rate,
                        failure_rate=failure_rate,
                        fees=values["fees"],
                    )
                )
            items.sort(key=lambda item: item.total_orders, reverse=True)
            return StatsPayments(
                from_date=start,
                to_date=end,
                items=items,
                total_fees=sum(item.fees for item in items),
            )

        return await self._cached(key, StatsPayments, build)

    async def funnel(self, from_date: date | None, to_date: date | None) -> StatsFunnel:
        start, end = self.resolve_period(from_date, to_date)
        key = f"funnel:{start.isoformat()}:{end.isoformat()}"

        async def build() -> StatsFunnel:
            metrics = await self._metrics_for_range(start, end)
            bounds_start, _ = day_bounds(start, self._timezone)
            _, bounds_end = day_bounds(end, self._timezone)
            ebook_page_views = await self._repository.count_page_views_matching(
                bounds_start,
                bounds_end,
                "/ebooks",
            )
            return StatsFunnel(
                from_date=start,
                to_date=end,
                page_views=metrics.page_views,
                ebook_page_views=ebook_page_views,
                orders_created=metrics.orders_created,
                orders_paid=metrics.orders_paid,
            )

        return await self._cached(key, StatsFunnel, build)

    async def export_orders(
        self,
        from_date: date | None,
        to_date: date | None,
    ) -> AsyncIterator[str]:
        start, end = self.resolve_period(from_date, to_date)
        bounds_start, _ = day_bounds(start, self._timezone)
        _, bounds_end = day_bounds(end, self._timezone)
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(
            [
                "public_id",
                "created_at",
                "paid_at",
                "buyer_email",
                "buyer_name",
                "ebook_title",
                "amount",
                "currency",
                "status",
                "payment_method_used",
                "net_amount",
            ]
        )
        yield buffer.getvalue()
        async for row in self._repository.stream_orders_for_export(
            bounds_start,
            bounds_end,
            self._export_batch_size,
        ):
            buffer.seek(0)
            buffer.truncate(0)
            writer.writerow(
                [
                    str(row.public_id),
                    row.created_at.isoformat(),
                    row.paid_at.isoformat() if row.paid_at is not None else "",
                    row.buyer_email,
                    row.buyer_name,
                    row.ebook_title,
                    row.amount,
                    row.currency,
                    row.status.value,
                    row.payment_method_used or "",
                    row.net_amount if row.net_amount is not None else "",
                ]
            )
            yield buffer.getvalue()

    async def _metrics_for_range(self, start: date, end: date) -> Metrics:
        days = await self._day_metrics(start, end)
        result = Metrics()
        for metrics in days.values():
            result = result + metrics
        return result

    async def _day_metrics(self, start: date, end: date) -> dict[date, Metrics]:
        today = datetime.now(self._timezone).date()
        historical_end = min(end, today - timedelta(days=1))
        days: dict[date, Metrics] = {}
        if start <= historical_end:
            stats = await self._repository.list_daily_stats(start, historical_end)
            for stat in stats:
                days[stat.date] = _metrics_from_stat(stat)
        if start <= today <= end:
            bounds_start, bounds_end = day_bounds(today, self._timezone)
            page_totals = await self._repository.page_view_totals(bounds_start, bounds_end)
            order_totals = await self._repository.order_totals(bounds_start, bounds_end)
            days[today] = Metrics(
                page_views=page_totals.page_views,
                unique_visitors=page_totals.unique_visitors,
                orders_created=order_totals.orders_created,
                orders_paid=order_totals.orders_paid,
                orders_refunded=order_totals.orders_refunded,
                revenue=order_totals.revenue,
                refunded_amount=order_totals.refunded_amount,
            )
        return days

    def _bucket(self, day: date, granularity: str) -> date:
        if granularity == "week":
            return day - timedelta(days=day.weekday())
        if granularity == "month":
            return date(day.year, day.month, 1)
        return day

    def _metric_value(self, metrics: Metrics, metric: str) -> int:
        if metric == "revenue":
            return metrics.net_revenue
        if metric == "orders":
            return metrics.orders_paid
        if metric == "visits":
            return metrics.page_views
        return metrics.unique_visitors

    async def _cached(
        self,
        key: str,
        model: type[T],
        builder: Callable[[], Awaitable[T]],
    ) -> T:
        cached = await self._cache.get(key)
        if cached is not None:
            return model.model_validate(cached)
        result = await builder()
        await self._cache.set(
            key,
            result.model_dump(mode="json", by_alias=True),
            self._cache_ttl_seconds,
        )
        return result
