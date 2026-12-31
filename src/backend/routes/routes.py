"""Compose feature routers; endpoint implementations live in their own modules."""
from fastapi import APIRouter

from backend.dependencies.auth_dependencies import ProtectedRoute
from backend.routes.auth import router as auth_router
from backend.routes.crops import router as crops_router
from backend.routes.fields import router as fields_router
from backend.routes.health import router as health_router
from backend.routes.plantings import router as plantings_router
from backend.routes.users import router as users_router

# Business endpoints are versioned (docs/17-api-contract.md); health stays unversioned.
# Only register/login are public. Mount every other feature router on the protected
# router: it then requires an active user's bearer token without per-route code.
public_v1_router = APIRouter(prefix="/api/v1")
public_v1_router.include_router(auth_router)

protected_v1_router = APIRouter(prefix="/api/v1", dependencies=[ProtectedRoute])
protected_v1_router.include_router(users_router)
protected_v1_router.include_router(crops_router)
protected_v1_router.include_router(fields_router)
protected_v1_router.include_router(plantings_router)

router = APIRouter()
router.include_router(health_router)
router.include_router(public_v1_router)
router.include_router(protected_v1_router)
