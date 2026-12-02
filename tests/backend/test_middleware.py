from fastapi.testclient import TestClient

from backend.config import Settings
from backend.application import create_app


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
