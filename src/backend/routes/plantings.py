"""Planting seasons of the authenticated user's fields."""
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from backend.dependencies.auth_dependencies import CurrentUser
from backend.dependencies.service_dependencies import get_planting_service
from backend.repositories.planting_repository import PlantingStatus
from backend.responses.error_response import ErrorResponse
from backend.responses.page import Page
from backend.responses.planting_response import PlantingResponse
from backend.schemas.base import ResourceId
from backend.schemas.entities import PlantingCreate
from backend.schemas.pagination import PageRequest, page_params
from backend.services.planting_service import PLANTINGS_RESOURCE, PlantingService

router = APIRouter(prefix="/fields/{field_id}/plantings", tags=["plantings"], responses={
    401: {"model": ErrorResponse, "description": "Missing or invalid token"},
    404: {"model": ErrorResponse, "description": "Field or referenced resource not found"},
    422: {"model": ErrorResponse, "description": "Invalid data"}})

Plantings = Annotated[PlantingService, Depends(get_planting_service)]
StatusFilter = Annotated[PlantingStatus, Query(description="Filter by season state")]


# The list route reads these from page.filters: declaring them twice would report errors twice.
def planting_filters(field_id: ResourceId, status: StatusFilter = "all") -> dict[str, Any]:
    return {"field": field_id, "status": status}


@router.get("", response_model=Page[PlantingResponse])
def list_plantings(user: CurrentUser, service: Plantings,
                   page: Annotated[PageRequest,
                                   Depends(page_params(PLANTINGS_RESOURCE, planting_filters))],
                   ) -> Page[PlantingResponse]:
    items, next_cursor = service.list_plantings(
        user.id, page.filters["field"], page.filters["status"], page)
    return Page[PlantingResponse](items=[PlantingResponse.model_validate(item) for item in items],
                                  next_cursor=next_cursor)


@router.post("", response_model=PlantingResponse, status_code=201,
             responses={409: {"model": ErrorResponse,
                              "description": "Field is archived or seasons overlap"}})
def create_planting(field_id: ResourceId, data: PlantingCreate, user: CurrentUser,
                    service: Plantings) -> PlantingResponse:
    return PlantingResponse.model_validate(service.create_planting(user.id, field_id, data))


@router.get("/{planting_id}", response_model=PlantingResponse)
def get_planting(field_id: ResourceId, planting_id: ResourceId, user: CurrentUser,
                 service: Plantings) -> PlantingResponse:
    return PlantingResponse.model_validate(service.get_planting(user.id, field_id, planting_id))
