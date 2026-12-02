from fastapi.testclient import TestClient

from backend.config import Settings
from backend.application import create_app


def test_error_envelopes_hide_inputs_and_internal_failures(caplog):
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
        failure_logs = [record for record in caplog.records
                        if record.name == "backend.middleware.failed_request_logging"
                        and record.exc_info is not None]
        assert len(failure_logs) == 1
        record = failure_logs[0]
        assert response.headers["X-Request-ID"] in record.getMessage()
        assert record.exc_info is not None
        assert record.exc_info[0] is RuntimeError
        assert record.exc_info[2] is not None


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
