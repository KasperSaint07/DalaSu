from typing import Annotated

from fastapi import Depends
from fastapi.testclient import TestClient

from backend.application import create_app
from backend.config import Settings
from backend.dependencies.service_dependencies import get_health_service
from backend.services.health_check_service import HealthCheckService


def test_services_are_reused_between_requests_and_isolated_between_apps():
    first = create_app(Settings(_env_file=None))
    second = create_app(Settings(_env_file=None))
    received = []

    @first.get("/test-service")
    def service_endpoint(service: Annotated[HealthCheckService, Depends(get_health_service)]):
        received.append(service)
        return {"ok": True}

    with TestClient(first) as client, TestClient(second):
        assert client.get("/test-service").status_code == 200
        assert client.get("/test-service").status_code == 200
        assert received[0] is received[1] is first.state.services.health_check_service
        assert received[0] is not second.state.services.health_check_service
        assert received[0].repository.pool is first.state.db
        pool = first.state.db
        assert not pool.closed
    assert pool.closed
    assert not hasattr(first.state, "services")


def test_service_dependency_can_be_overridden():
    class HealthyService:
        def readiness(self):
            return "ok"

    app = create_app(Settings(_env_file=None))
    app.dependency_overrides[get_health_service] = lambda: HealthyService()
    with TestClient(app) as client:
        assert client.get("/health/ready").json() == {"status": "ok"}
