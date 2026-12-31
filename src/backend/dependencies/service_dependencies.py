"""Expose application-owned objects through FastAPI Depends."""
from typing import Annotated

from fastapi import Depends, Request

from backend.dependencies.service_container import ServiceContainer
from backend.services.auth_service import AuthService
from backend.services.crop_service import CropService
from backend.services.field_service import FieldService
from backend.services.health_check_service import HealthCheckService
from backend.services.planting_service import PlantingService
from backend.services.user_service import UserService


def get_service_container(request: Request) -> ServiceContainer:
    return request.app.state.services


def get_health_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> HealthCheckService:
    return services.health_check_service


def get_auth_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> AuthService:
    return services.auth_service


def get_user_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> UserService:
    return services.user_service


def get_crop_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> CropService:
    return services.crop_service


def get_field_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> FieldService:
    return services.field_service


def get_planting_service(
    services: Annotated[ServiceContainer, Depends(get_service_container)],
) -> PlantingService:
    return services.planting_service
