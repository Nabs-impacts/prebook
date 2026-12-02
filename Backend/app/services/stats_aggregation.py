import json
import logging
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from app.repositories.stats import OrderTotals, StatsRepository
from app.repositories.tracking import TrackingRepository

logger = logging.getLogger("prebook.stats")


def day_bounds(day: date, timezone: ZoneInfo) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=timezone)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=timezone)
    return start.astimezone(UTC), end.astimezone(UTC)


class StatsAggregationService:
    def __init__(
        self,
        repository: StatsRepository,
        tracking_repository: TrackingRepository,
        *,
        timezone: ZoneInfo,
        retention_days: int,
        batch_size: int,
    ) -> None:
        self._repository = repository
        self._tracking_repository = tracking_repository
        self._timezone = timezone
        self._retention_days = retention_days
        self._batch_size = batch_size

    async def flush_page_views(self) -> int:
        inserted = 0
        while True:
            raw_events = await self._tracking_repository.dequeue_batch(self._batch_size)
            if not raw_events:
                break
            events = [event for event in map(self._parse_event, raw_events) if event is not None]
            await self._repository.bulk_insert_page_views(events)
            await self._repository.commit()
            await self._tracking_repository.trim(len(raw_events))
            inserted += len(events)
        return inserted

    async def aggregate_recent(self) -> int:
        today = datetime.now(self._timezone).date()
        await self.aggregate_day(today)
        await self.aggregate_day(today - timedelta(days=1))
        return 2

    async def aggregate_day(self, day: date) -> None:
        start, end = day_bounds(day, self._timezone)
        page_totals = await self._repository.page_view_totals(start, end)
        order_totals = await self._repository.order_totals(start, end)
        ebook_pages = await self._repository.page_view_totals_by_ebook(start, end)
        ebook_orders = await self._repository.order_totals_by_ebook(start, end)

        rows: list[dict[str, Any]] = [
            self._row(day, None, page_totals.page_views, page_totals.unique_visitors, order_totals)
        ]
        pages_by_ebook = {item.ebook_id: item for item in ebook_pages}
        orders_by_ebook = {item.ebook_id: item.totals for item in ebook_orders}
        for ebook_id in set(pages_by_ebook) | set(orders_by_ebook):
            page_item = pages_by_ebook.get(ebook_id)
            totals = orders_by_ebook.get(ebook_id, OrderTotals())
            rows.append(
                self._row(
                    day,
                    ebook_id,
                    page_item.page_views if page_item is not None else 0,
                    page_item.unique_visitors if page_item is not None else 0,
                    totals,
                )
            )
        await self._repository.upsert_daily_stats(rows)
        await self._repository.commit()

    async def purge_page_views(self) -> int:
        cutoff = datetime.now(UTC) - timedelta(days=self._retention_days)
        deleted = await self._repository.delete_page_views_before(cutoff)
        await self._repository.commit()
        return deleted

    def _row(
        self,
        day: date,
        ebook_id: Any,
        page_views: int,
        unique_visitors: int,
        totals: OrderTotals,
    ) -> dict[str, Any]:
        return {
            "id": uuid4(),
            "date": day,
            "ebook_id": ebook_id,
            "page_views": page_views,
            "unique_visitors": unique_visitors,
            "orders_created": totals.orders_created,
            "orders_paid": totals.orders_paid,
            "orders_refunded": totals.orders_refunded,
            "revenue": totals.revenue,
            "refunded_amount": totals.refunded_amount,
        }

    def _parse_event(self, raw: str) -> dict[str, Any] | None:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(payload, dict):
            return None
        path = payload.get("path")
        visitor_hash = payload.get("visitor_hash")
        created_at = payload.get("created_at")
        referrer = payload.get("referrer")
        if not isinstance(path, str) or not path.startswith("/"):
            return None
        if not isinstance(visitor_hash, str) or not visitor_hash:
            return None
        if not isinstance(created_at, str):
            return None
        try:
            parsed_created_at = datetime.fromisoformat(created_at)
        except ValueError:
            return None
        if parsed_created_at.tzinfo is None:
            parsed_created_at = parsed_created_at.replace(tzinfo=UTC)
        return {
            "path": path[:2048],
            "visitor_hash": visitor_hash[:64],
            "referrer": referrer[:2048] if isinstance(referrer, str) else None,
            "created_at": parsed_created_at,
        }
