"""Fields and soil versions of the authenticated user."""
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.dependencies.auth_dependencies import CurrentUser
from backend.dependencies.service_dependencies import get_field_service
from backend.responses.error_response import ErrorResponse
from backend.responses.field_response import FieldResponse
from backend.responses.page import Page
from backend.schemas.base import ResourceId
from backend.schemas.entities import FieldCreate, SoilCreate, SoilRead
from backend.schemas.pagination import PageRequest, page_params
from backend.services.field_service import FIELDS_RESOURCE, SOIL_RESOURCE, FieldService

router = APIRouter(prefix="/fields", tags=["fields"], responses={
    401: {"model": ErrorResponse, "description": "Missing or invalid token"},
    422: {"model": ErrorResponse, "description": "Invalid data"}})

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Field not found"}}
ARCHIVED = {409: {"model": ErrorResponse, "description": "Field is archived"}}

Fields = Annotated[FieldService, Depends(get_field_service)]
ArchivedFilter = Annotated[bool, Query(description="true lists only archived fields")]


# List routes read these from page.filters: declaring them twice would report errors twice.
def field_filters(archived: ArchivedFilter = False) -> dict[str, Any]:
    return {"archived": archived}


def soil_filters(field_id: ResourceId) -> dict[str, Any]:
    return {"field": field_id}


@router.get("", response_model=Page[FieldResponse])
def list_fields(user: CurrentUser, service: Fields,
                page: Annotated[PageRequest, Depends(page_params(FIELDS_RESOURCE, field_filters))],
                ) -> Page[FieldResponse]:
    items, next_cursor = service.list_fields(user.id, page.filters["archived"], page)
    return Page[FieldResponse](items=[FieldResponse.model_validate(item) for item in items],
                               next_cursor=next_cursor)


@router.post("", response_model=FieldResponse, status_code=201)
def create_field(data: FieldCreate, user: CurrentUser, service: Fields, request: Request,
                 response: Response) -> FieldResponse:
    field = service.create_field(user.id, data)
    response.headers["Location"] = str(request.app.url_path_for("get_field", field_id=field.id))
    return FieldResponse.model_validate(field)


@router.get("/{field_id}", response_model=FieldResponse, responses=NOT_FOUND)
def get_field(field_id: ResourceId, user: CurrentUser, service: Fields) -> FieldResponse:
    return FieldResponse.model_validate(service.get_field(user.id, field_id))


@router.get("/{field_id}/soil", response_model=Page[SoilRead], responses=NOT_FOUND)
def list_soil(user: CurrentUser, service: Fields,
              page: Annotated[PageRequest, Depends(page_params(SOIL_RESOURCE, soil_filters))],
              ) -> Page[SoilRead]:
    items, next_cursor = service.list_soil(user.id, page.filters["field"], page)
    return Page[SoilRead](items=[SoilRead.model_validate(item) for item in items],
                          next_cursor=next_cursor)


@router.post("/{field_id}/soil", response_model=SoilRead, status_code=201,
             responses=NOT_FOUND | ARCHIVED)
def create_soil(field_id: ResourceId, data: SoilCreate, user: CurrentUser,
                service: Fields) -> SoilRead:
    return SoilRead.model_validate(service.create_soil(user.id, field_id, data))
