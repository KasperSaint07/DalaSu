"""Current-account endpoints; the reference example of a protected route."""
from fastapi import APIRouter

from backend.dependencies.auth_dependencies import CurrentUser
from backend.responses.error_response import ErrorResponse
from backend.schemas.entities import UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead,
            responses={401: {"model": ErrorResponse, "description": "Missing or invalid token"}})
def read_me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)
