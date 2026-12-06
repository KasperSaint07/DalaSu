"""Bearer-token dependencies for protected routes.

Usage in any router:

    user: Annotated[AuthenticatedUser, Depends(get_current_active_user)]

or the shorthand ``user: CurrentUser``.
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
