"""Compose feature routers; endpoint implementations live in their own modules."""
from fastapi import APIRouter

from backend.routes.auth import router as auth_router
from backend.routes.health import router as health_router
from backend.routes.users import router as users_router

# Business endpoints are versioned (docs/17-api-contract.md); health stays unversioned.
api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)

router = APIRouter()
router.include_router(health_router)
router.include_router(api_v1_router)
