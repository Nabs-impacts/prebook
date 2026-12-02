from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class StatsPeriod(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_date: date = Field(alias="from")
    to_date: date = Field(alias="to")


class OverviewMetrics(BaseModel):
    revenue: int
    orders_paid: int
    average_order_value: float
    page_views: int
    unique_visitors: int
    conversion_rate: float


class StatsOverview(StatsPeriod):
    revenue: int
    orders_paid: int
    average_order_value: float
    page_views: int
    unique_visitors: int
    conversion_rate: float
    previous_from: date = Field(alias="previous_from")
    previous_to: date = Field(alias="previous_to")
    previous: OverviewMetrics
    comparison: dict[str, float | None]


class TimeseriesPoint(BaseModel):
    period: date
    value: int


class StatsTimeseries(StatsPeriod):
    metric: str
    granularity: str
    points: list[TimeseriesPoint]


class EbookStatItem(BaseModel):
    ebook_id: UUID
    title: str
    slug: str
    orders_paid: int
    revenue: int
    refunded_amount: int
    net_revenue: int


class StatsEbooks(StatsPeriod):
    items: list[EbookStatItem]


class PageStatItem(BaseModel):
    path: str
    page_views: int


class StatsPages(StatsPeriod):
    items: list[PageStatItem]


class ReferrerStatItem(BaseModel):
    referrer: str
    page_views: int


class StatsReferrers(StatsPeriod):
    items: list[ReferrerStatItem]


class PaymentMethodStatItem(BaseModel):
    payment_method: str
    total_orders: int
    successful_orders: int
    failed_orders: int
    success_rate: float
    failure_rate: float
    fees: int


class StatsPayments(StatsPeriod):
    items: list[PaymentMethodStatItem]
    total_fees: int


class StatsFunnel(StatsPeriod):
    page_views: int
    ebook_page_views: int
    orders_created: int
    orders_paid: int
