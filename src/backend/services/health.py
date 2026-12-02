"""Readiness policy, without HTTP or database-driver dependencies."""
from typing import Protocol

from backend.models.health import HealthStatus


class ReadinessRepository(Protocol):
    def check_database(self) -> None: ...


class HealthService:
    def __init__(self, repository: ReadinessRepository):
        self.repository = repository

    def readiness(self) -> HealthStatus:
        self.repository.check_database()
        return HealthStatus.OK
