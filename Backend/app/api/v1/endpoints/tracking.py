from fastapi import APIRouter, Request, Response, status

from app.core.deps import TrackingServiceDep
from app.core.request import client_ip
from app.schemas.tracking import PageViewCreate

public_router = APIRouter(prefix="/track")


@public_router.post("/pageview", status_code=status.HTTP_204_NO_CONTENT)
async def track_pageview(
    payload: PageViewCreate,
    request: Request,
    service: TrackingServiceDep,
) -> Response:
    await service.record(payload, client_ip(request), request.headers.get("user-agent"))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
