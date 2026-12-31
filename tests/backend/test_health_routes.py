from contextlib import contextmanager
from psycopg import OperationalError

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.application import create_app
from backend.dependencies.service_container import create_service_container


def test_liveness_docs_and_not_found():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        response = client.get("/health/live")
        assert response.json() == {"status": "ok"}
        assert response.headers["X-Request-ID"]
        assert "/health/ready" in client.get("/openapi.json").json()["paths"]
        response = client.get("/api/v1/unknown")
        assert response.status_code == 404
        assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]


def test_readiness_checks_schema_and_handles_database_failure():
    class Database:
        fail = False

        @contextmanager
        def connection(self):
            if self.fail:
                raise OperationalError("private database credentials")
            yield self

        def execute(self, sql):
            assert sql == "SELECT 1 FROM users LIMIT 0"

    app = create_app(Settings(_env_file=None))
    with TestClient(app) as client:
        db = Database()
        app.state.services = create_service_container(db, app.state.settings)
        assert client.get("/health/ready").status_code == 200
        db.fail = True
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert "private" not in response.text
        assert client.get("/health/live").status_code == 200
