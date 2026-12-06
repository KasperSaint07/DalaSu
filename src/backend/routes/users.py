"""Current-account endpoints; the reference example of a protected route."""
from typing import Annotated

from fastapi import APIRouter, Depends

from backend.dependencies.auth_dependencies import CurrentUser
from backend.dependencies.service_dependencies import get_user_service
from backend.responses.error_response import ErrorResponse
from backend.schemas.entities import UserRead, UserUpdate
from backend.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Missing or invalid token"}}


@router.get("/me", response_model=UserRead, responses=UNAUTHORIZED)
def read_me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)


@router.patch("/me", response_model=UserRead,
              responses={**UNAUTHORIZED,
                         422: {"model": ErrorResponse, "description": "Invalid or empty update"}})
def update_me(body: UserUpdate, user: CurrentUser,
              service: Annotated[UserService, Depends(get_user_service)]) -> UserRead:
    return UserRead.model_validate(service.update_profile(user, body))
