"""Operational health endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends

from backend.dependencies.service_dependencies import get_health_service
from backend.responses.error_response import ErrorResponse
from backend.responses.health_check_response import HealthCheckResponse
from backend.services.health_check_service import HealthCheckService

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_model=HealthCheckResponse)
def live() -> HealthCheckResponse:
    return HealthCheckResponse(status="ok")


@router.get("/ready", response_model=HealthCheckResponse,
            responses={503: {"model": ErrorResponse, "description": "Database unavailable"}})
def ready(service: Annotated[HealthCheckService, Depends(get_health_service)]) -> HealthCheckResponse:
    return HealthCheckResponse(status=service.readiness())
