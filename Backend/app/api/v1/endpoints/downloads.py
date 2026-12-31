from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Request, Response, UploadFile, status
from fastapi.responses import RedirectResponse, StreamingResponse

from app.core.config import get_settings
from app.core.deps import DownloadServiceDep, RequireAdminDep
from app.core.errors import ServiceUnavailableError
from app.core.request import client_ip
from app.schemas.download import (
    AdminOrderDownloadsResponse,
    DownloadResendRequest,
    GenericMessageResponse,
    WatermarkTraceResponse,
)

public_router = APIRouter(prefix="/downloads")
admin_router = APIRouter(prefix="/admin/orders")
watermarks_router = APIRouter(prefix="/admin/watermarks")


@public_router.get("/{token}")
async def download_file(
    token: str,
    request: Request,
    service: DownloadServiceDep,
) -> Response:
    target = await service.request_download(
        token,
        client_ip(request),
        request.headers.get("user-agent"),
    )
    headers = {
        "Content-Disposition": f'attachment; filename="{target.filename}"',
        "Cache-Control": "no-store",
    }
    if target.redirect_url is not None:
        return RedirectResponse(
            target.redirect_url,
            status_code=status.HTTP_302_FOUND,
            headers=headers,
        )
    if target.stream is None:
        raise ServiceUnavailableError("Le fichier n'est pas disponible.")
    return StreamingResponse(
        target.stream,
        media_type="application/pdf",
        headers=headers,
    )


@public_router.post("/resend", response_model=GenericMessageResponse)
async def resend_download_link(
    payload: DownloadResendRequest,
    request: Request,
    service: DownloadServiceDep,
) -> GenericMessageResponse:
    await service.resend(payload.order_public_id, str(payload.email), client_ip(request))
    return GenericMessageResponse()


@admin_router.get(
    "/{order_id}/downloads",
    response_model=AdminOrderDownloadsResponse,
)
async def list_order_downloads(
    order_id: UUID,
    _: RequireAdminDep,
    service: DownloadServiceDep,
) -> AdminOrderDownloadsResponse:
    return await service.list_admin_downloads(order_id)


@admin_router.post(
    "/{order_id}/regenerate",
    response_model=AdminOrderDownloadsResponse,
)
async def regenerate_order_download(
    order_id: UUID,
    request: Request,
    actor: RequireAdminDep,
    service: DownloadServiceDep,
) -> AdminOrderDownloadsResponse:
    return await service.regenerate(actor.id, order_id, client_ip(request))


@admin_router.post(
    "/{order_id}/resend-delivery",
    response_model=GenericMessageResponse,
)
async def resend_order_delivery(
    order_id: UUID,
    request: Request,
    actor: RequireAdminDep,
    service: DownloadServiceDep,
) -> GenericMessageResponse:
    await service.admin_resend_delivery(actor.id, order_id, client_ip(request))
    return GenericMessageResponse(
        message="Si la commande est éligible, la livraison a été renvoyée."
    )


@admin_router.post("/{order_id}/revoke", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_order_downloads(
    order_id: UUID,
    request: Request,
    actor: RequireAdminDep,
    service: DownloadServiceDep,
) -> None:
    await service.revoke(actor.id, order_id, client_ip(request))


@watermarks_router.post("/trace", response_model=WatermarkTraceResponse)
async def trace_watermark(
    request: Request,
    actor: RequireAdminDep,
    service: DownloadServiceDep,
    file: Annotated[UploadFile, File()],
) -> WatermarkTraceResponse:
    limit = get_settings().WATERMARK_MAX_TRACE_BYTES
    content = await file.read(limit + 1)
    return await service.trace(actor.id, content, client_ip(request))
