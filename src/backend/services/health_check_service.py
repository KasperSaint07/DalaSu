"""Readiness policy, without HTTP or database-driver dependencies."""
from typing import Literal, Protocol

class ReadinessRepository(Protocol):
    def check_database(self) -> None: ...


class HealthCheckService:
    def __init__(self, repository: ReadinessRepository):
        self.repository = repository

    def readiness(self) -> Literal["ok"]:
        self.repository.check_database()
        return "ok"
