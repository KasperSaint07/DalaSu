"""Public account endpoints: registration and login."""
from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.dependencies.service_dependencies import get_auth_service
from backend.responses.error_response import ErrorResponse
from backend.responses.token_response import TokenResponse
from backend.schemas.entities import LoginRequest, UserCreate, UserRead
from backend.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED,
             responses={409: {"model": ErrorResponse, "description": "Email already registered"},
                        422: {"model": ErrorResponse, "description": "Invalid registration data"}})
def register(body: UserCreate,
             service: Annotated[AuthService, Depends(get_auth_service)]) -> UserRead:
    return UserRead.model_validate(service.register(body))


@router.post("/login", response_model=TokenResponse,
             responses={401: {"model": ErrorResponse, "description": "Invalid email or password"},
                        422: {"model": ErrorResponse, "description": "Invalid login data"}})
def login(body: LoginRequest,
          service: Annotated[AuthService, Depends(get_auth_service)]) -> TokenResponse:
    issued = service.login(body.email, body.password.get_secret_value())
    return TokenResponse(access_token=issued.access_token, expires_in=issued.expires_in)
