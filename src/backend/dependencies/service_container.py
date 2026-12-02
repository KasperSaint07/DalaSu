"""Build reusable, stateless services once per application lifetime."""
from dataclasses import dataclass

from psycopg_pool import ConnectionPool

from backend.repositories.database_health_repository import DatabaseHealthRepository
from backend.services.health_check_service import HealthCheckService


@dataclass(frozen=True)
class ServiceContainer:
    health_check_service: HealthCheckService


def create_service_container(pool: ConnectionPool) -> ServiceContainer:
    repository = DatabaseHealthRepository(pool)
    return ServiceContainer(health_check_service=HealthCheckService(repository))
