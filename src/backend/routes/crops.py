"""Crop catalog: shared, read-only FAO-56 parameter versions (requires a token)."""
from typing import Annotated

from fastapi import APIRouter, Depends

from backend.dependencies.service_dependencies import get_crop_service
from backend.responses.error_response import ErrorResponse
from backend.responses.page import Page
from backend.schemas.entities import CropRead
from backend.schemas.pagination import PageRequest, page_params
from backend.services.crop_service import CROPS_RESOURCE, CropService

router = APIRouter(prefix="/crops", tags=["crops"])


@router.get("", response_model=Page[CropRead],
            responses={401: {"model": ErrorResponse, "description": "Missing or invalid token"},
                       422: {"model": ErrorResponse, "description": "Invalid limit or cursor"}})
def list_crops(page: Annotated[PageRequest, Depends(page_params(CROPS_RESOURCE))],
               service: Annotated[CropService, Depends(get_crop_service)]) -> Page[CropRead]:
    items, next_cursor = service.list_crops(page)
    return Page[CropRead](items=[CropRead.model_validate(item) for item in items],
                          next_cursor=next_cursor)
