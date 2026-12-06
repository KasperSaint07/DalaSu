"""Bearer-token dependencies for protected routes.

Every router mounted on ``protected_v1_router`` (routes/routes.py) already requires an
active user through ``ProtectedRoute``. A route that needs the user writes

    def handler(user: CurrentUser): ...

FastAPI resolves the dependency once per request, so this adds no second token check.
Use ``get_current_user`` directly only where inactive accounts must be allowed.
"""
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.dependencies.service_dependencies import get_auth_service
from backend.exceptions.domain import NotAuthenticated
from backend.services.auth_service import AuthenticatedUser, AuthService

# auto_error=False: missing/non-Bearer headers go through our 401 error envelope.
bearer_scheme = HTTPBearer(auto_error=False, bearerFormat="JWT",
                           description="Access token from POST /api/v1/auth/login")


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthenticatedUser:
    if credentials is None:
        raise NotAuthenticated()
    return service.authenticate(credentials.credentials)


def get_current_active_user(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AuthenticatedUser:
    if not user.is_active:
        raise NotAuthenticated()
    return user


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_active_user)]

# Router-level guard: APIRouter(dependencies=[ProtectedRoute]).
ProtectedRoute = Depends(get_current_active_user)
