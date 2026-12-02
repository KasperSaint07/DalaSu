from typing import Annotated

from fastapi import APIRouter, Depends

from backend.dependencies.health import get_health_service
from backend.models.health import HealthStatus
from backend.schemas.errors import ErrorResponse
from backend.schemas.health import HealthResponse
from backend.services.health import HealthService

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_model=HealthResponse)
def live() -> HealthResponse:
    return HealthResponse(status=HealthStatus.OK)


@router.get("/ready", response_model=HealthResponse,
            responses={503: {"model": ErrorResponse, "description": "Database unavailable"}})
def ready(service: Annotated[HealthService, Depends(get_health_service)]) -> HealthResponse:
    return HealthResponse(status=service.readiness())
