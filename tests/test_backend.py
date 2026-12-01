from contextlib import contextmanager

from fastapi.testclient import TestClient
from psycopg import OperationalError

from backend.config import Settings
from backend.main import create_app


def test_liveness_docs_and_not_found():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        response = client.get("/health/live")
        assert response.json() == {"status": "ok"}
        assert response.headers["X-Request-ID"]
        assert "/health/ready" in client.get("/openapi.json").json()["paths"]
        response = client.get("/api/v1/fields")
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
        app.state.db = db = Database()
        assert client.get("/health/ready").status_code == 200
        db.fail = True
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert "private" not in response.text
        assert client.get("/health/live").status_code == 200


def test_error_envelopes_hide_inputs_and_internal_failures():
    app = create_app(Settings(_env_file=None))

    @app.get("/test-validation")
    def validation(count: int):
        return count

    @app.get("/test-error")
    def failure():
        raise RuntimeError("private token")

    with TestClient(app) as client:
        response = client.get("/test-validation?count=private-password")
        assert response.status_code == 422
        assert response.json()["error"]["details"][0]["field"] == "query.count"
        assert "private-password" not in response.text
        response = client.get("/test-error")
        assert response.status_code == 500
        assert "private token" not in response.text
        assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]


def test_cors_is_explicit_and_request_ids_are_generated():
    with TestClient(create_app(Settings(_env_file=None, cors_origins=["http://localhost:3000"]))) as client:
        response = client.get("/health/live", headers={
            "Origin": "http://localhost:3000", "X-Request-ID": "untrusted",
        })
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert response.headers["X-Request-ID"] != "untrusted"
        response = client.get("/health/live", headers={"Origin": "https://unknown.example"})
        assert "access-control-allow-origin" not in response.headers


def test_cors_allows_idempotency_preflight():
    with TestClient(create_app(Settings(_env_file=None, cors_origins=["http://localhost:3000"]))) as client:
        headers = {
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type,idempotency-key",
        }
        response = client.options("/api/v1/fields", headers=headers)
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == headers["Origin"]
        assert "idempotency-key" in response.headers["access-control-allow-headers"].lower()
        headers["Origin"] = "https://unknown.example"
        response = client.options("/api/v1/fields", headers=headers)
        assert response.status_code == 400
        assert "access-control-allow-origin" not in response.headers


def test_internal_error_keeps_cors_and_request_id():
    app = create_app(Settings(_env_file=None, cors_origins=["http://localhost:3000"]))

    @app.get("/test-error")
    def failure():
        raise RuntimeError("private token")

    with TestClient(app) as client:
        response = client.get("/test-error", headers={"Origin": "http://localhost:3000"})
        assert response.status_code == 500
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert "x-request-id" in response.headers["access-control-expose-headers"].lower()
        assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
        assert "private token" not in response.text


def test_invalid_json_is_distinct_from_body_validation():
    app = create_app(Settings(_env_file=None))

    @app.post("/test-json")
    def body(payload: dict):
        return payload

    with TestClient(app) as client:
        response = client.post("/test-json", content='{"password":"private-password",',
                               headers={"Content-Type": "application/json"})
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_JSON"
        assert response.json()["error"]["details"] == []
        assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
        assert "private-password" not in response.text
        response = client.post("/test-json", json=["wrong body type"])
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
