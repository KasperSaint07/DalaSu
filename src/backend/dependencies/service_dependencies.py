"""Expose application-owned objects through FastAPI Depends."""
from typing import Annotated

from fastapi import Depends, Request

from backend.dependencies.service_container import ServiceContainer
from backend.services.health_check_service import HealthCheckService


def get_service_container(request: Request) -> ServiceContainer:
    return request.app.state.services


def get_health_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> HealthCheckService:
    return services.health_check_service
