from collections.abc import AsyncIterator
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.core.deps import RequireAdminDep, RequireSuperAdminDep, StatsServiceDep
from app.schemas.stats import (
    StatsEbooks,
    StatsFunnel,
    StatsOverview,
    StatsPages,
    StatsPayments,
    StatsReferrers,
    StatsTimeseries,
)

admin_router = APIRouter(prefix="/admin/stats")

FromDate = Annotated[date | None, Query(alias="from")]
ToDate = Annotated[date | None, Query(alias="to")]


@admin_router.get("/overview", response_model=StatsOverview)
async def stats_overview(
    _: RequireAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
) -> StatsOverview:
    return await service.overview(from_date, to_date)


@admin_router.get("/timeseries", response_model=StatsTimeseries)
async def stats_timeseries(
    _: RequireAdminDep,
    service: StatsServiceDep,
    metric: Annotated[str, Query(pattern="^(revenue|orders|visits|visitors)$")],
    granularity: Annotated[str, Query(pattern="^(day|week|month)$")] = "day",
    from_date: FromDate = None,
    to_date: ToDate = None,
) -> StatsTimeseries:
    return await service.timeseries(metric, granularity, from_date, to_date)


@admin_router.get("/ebooks", response_model=StatsEbooks)
async def stats_ebooks(
    _: RequireAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
) -> StatsEbooks:
    return await service.ebooks(from_date, to_date)


@admin_router.get("/pages", response_model=StatsPages)
async def stats_pages(
    _: RequireAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> StatsPages:
    return await service.pages(from_date, to_date, limit)


@admin_router.get("/referrers", response_model=StatsReferrers)
async def stats_referrers(
    _: RequireAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> StatsReferrers:
    return await service.referrers(from_date, to_date, limit)


@admin_router.get("/payments", response_model=StatsPayments)
async def stats_payments(
    _: RequireAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
) -> StatsPayments:
    return await service.payments(from_date, to_date)


@admin_router.get("/funnel", response_model=StatsFunnel)
async def stats_funnel(
    _: RequireAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
) -> StatsFunnel:
    return await service.funnel(from_date, to_date)


@admin_router.get("/export.csv")
async def stats_export_csv(
    _: RequireSuperAdminDep,
    service: StatsServiceDep,
    from_date: FromDate = None,
    to_date: ToDate = None,
) -> StreamingResponse:
    start, end = service.resolve_period(from_date, to_date)
    stream: AsyncIterator[str] = service.export_orders(start, end)
    return StreamingResponse(
        stream,
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                f'attachment; filename="orders_{start.isoformat()}_{end.isoformat()}.csv"'
            )
        },
    )
