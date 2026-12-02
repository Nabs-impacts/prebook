from fastapi import APIRouter, Response, status

from app.core.deps import HealthServiceDep
from app.schemas.health import HealthResponse, HealthStatus, LivenessResponse

router = APIRouter()


@router.get("/health", response_model=LivenessResponse)
async def read_health(service: HealthServiceDep) -> LivenessResponse:
    return service.liveness()


@router.get("/ready", response_model=HealthResponse)
async def read_readiness(response: Response, service: HealthServiceDep) -> HealthResponse:
    health = await service.check()
    if health.status is not HealthStatus.OK:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return health
