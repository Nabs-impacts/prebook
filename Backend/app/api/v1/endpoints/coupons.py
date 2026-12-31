from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response, status

from app.core.deps import CouponServiceDep, RequireAdminDep
from app.core.request import client_ip
from app.schemas.coupon import (
    CouponCreate,
    CouponListResponse,
    CouponRead,
    CouponUpdate,
    CouponValidateRequest,
    CouponValidationResponse,
)

public_router = APIRouter(prefix="/coupons")
admin_router = APIRouter(prefix="/admin/coupons")


@public_router.post("/validate", response_model=CouponValidationResponse)
async def validate_coupon(
    payload: CouponValidateRequest,
    request: Request,
    service: CouponServiceDep,
) -> CouponValidationResponse:
    return await service.validate_public(payload, client_ip(request))


@admin_router.get("", response_model=CouponListResponse)
async def list_coupons(
    _: RequireAdminDep,
    service: CouponServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CouponListResponse:
    return await service.list_coupons(page, page_size)


@admin_router.get("/{coupon_id}", response_model=CouponRead)
async def get_coupon(
    coupon_id: UUID,
    _: RequireAdminDep,
    service: CouponServiceDep,
) -> CouponRead:
    return await service.get_coupon(coupon_id)


@admin_router.post(
    "",
    response_model=CouponRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_coupon(
    payload: CouponCreate,
    request: Request,
    actor: RequireAdminDep,
    service: CouponServiceDep,
) -> CouponRead:
    return await service.create_coupon(actor.id, payload, client_ip(request))


@admin_router.patch("/{coupon_id}", response_model=CouponRead)
async def update_coupon(
    coupon_id: UUID,
    payload: CouponUpdate,
    request: Request,
    actor: RequireAdminDep,
    service: CouponServiceDep,
) -> CouponRead:
    return await service.update_coupon(actor.id, coupon_id, payload, client_ip(request))


@admin_router.delete("/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_coupon(
    coupon_id: UUID,
    request: Request,
    actor: RequireAdminDep,
    service: CouponServiceDep,
) -> Response:
    await service.delete_coupon(actor.id, coupon_id, client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
