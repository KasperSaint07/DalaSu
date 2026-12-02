"""Wire request-scoped services to the application database pool."""
from fastapi import Request

from backend.repositories.health import HealthRepository
from backend.services.health import HealthService


def get_health_service(request: Request) -> HealthService:
    return HealthService(HealthRepository(request.app.state.db))
