"""Auth HTTP behavior with an in-memory user store in place of PostgreSQL."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from itertools import count

import jwt
import pytest
from fastapi.testclient import TestClient

from backend.application import create_app
from backend.config import Settings
from backend.dependencies.service_dependencies import get_auth_service
from backend.exceptions.domain import EmailAlreadyExists
from backend.repositories.user_repository import UserRecord
from backend.services.auth_service import AuthService
from backend.services.password_hasher import PasswordHasher
from backend.services.token_service import TokenService

# 64 bytes so the HS512 algorithm-confusion case raises no key-length warning.
SECRET = "route-test-jwt-secret-" + "0123456789abcdef" * 2 + "0123456789"
PASSWORD = "correct-horse-battery"
REGISTRATION = {"email": " Farmer@Example.COM ", "password": PASSWORD,
                "display_name": " Алия ", "language_code": "kk"}


class InMemoryUsers:
    def __init__(self):
        self.rows: dict[int, UserRecord] = {}
        self.ids = count(1)

    def create(self, email, password_hash, display_name, language_code):
        if any(row.email == email for row in self.rows.values()):
            raise EmailAlreadyExists()
        record = UserRecord(id=next(self.ids), email=email, password_hash=password_hash,
                            display_name=display_name, language_code=language_code,
                            is_active=True, created_at=datetime.now(timezone.utc))
        self.rows[record.id] = record
        return record

    def get_by_email(self, email):
        return next((row for row in self.rows.values() if row.email == email), None)

    def get_by_id(self, user_id):
        return self.rows.get(user_id)


@pytest.fixture
def users():
    return InMemoryUsers()


@pytest.fixture
def client(users):
    app = create_app(Settings(_env_file=None))
    service = AuthService(users, PasswordHasher(), TokenService(SECRET, "HS256", 60))
    app.dependency_overrides[get_auth_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client


def register(client, **overrides):
    return client.post("/api/v1/auth/register", json={**REGISTRATION, **overrides})


def login(client, email="farmer@example.com", password=PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def assert_unauthorized(response, code="UNAUTHORIZED"):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == code


def test_register_returns_normalized_user_without_password(client, users):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body == {"id": "1", "email": "farmer@example.com", "display_name": "Алия",
                    "language_code": "kk", "created_at": body["created_at"]}
    assert body["created_at"].endswith("Z")
    assert PASSWORD not in response.text and "hash" not in response.text
    stored = users.rows[1].password_hash
    assert stored.startswith("$argon2") and PASSWORD not in stored


def test_register_duplicate_email_conflicts_case_insensitively(client):
    assert register(client).status_code == 201
    response = register(client, email="FARMER@example.com")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_EXISTS"


@pytest.mark.parametrize("password", ["short-pass1", "x" * 129])
def test_register_rejects_password_length_without_echoing_it(client, password):
    response = register(client, password=password)
    assert response.status_code == 422
    assert password not in response.text


def test_login_returns_bearer_token_for_user(client):
    register(client)
    response = login(client, email=" FARMER@example.com ")
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    claims = jwt.decode(body["access_token"], SECRET, algorithms=["HS256"])
    assert claims["sub"] == "1"
    assert claims["exp"] - claims["iat"] == 3600


def test_login_failures_are_indistinguishable(client):
    register(client)
    wrong_password = login(client, password="wrong-password-123")
    unknown_email = login(client, email="nobody@example.com")
    for response in (wrong_password, unknown_email):
        assert_unauthorized(response, "INVALID_CREDENTIALS")
        assert "wrong-password-123" not in response.text
    assert wrong_password.json()["error"]["message"] == unknown_email.json()["error"]["message"]


def test_login_rejects_inactive_user(client, users):
    register(client)
    users.rows[1] = replace(users.rows[1], is_active=False)
    assert_unauthorized(login(client), "INVALID_CREDENTIALS")


def test_me_with_valid_token(client):
    registered = register(client).json()
    token = login(client).json()["access_token"]
    response = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == registered


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Basic Zm9vOmJhcg=="},
                                     {"Authorization": "Bearer"}])
def test_me_without_bearer_token(client, headers):
    assert_unauthorized(client.get("/api/v1/users/me", headers=headers))


def token_for(subject="1", secret=SECRET, algorithm="HS256", issued=None, lifetime=3600):
    issued = issued or datetime.now(timezone.utc)
    return jwt.encode({"sub": subject, "iat": issued, "exp": issued + timedelta(seconds=lifetime)},
                      secret, algorithm=algorithm)


@pytest.mark.parametrize("token", [
    "not-a-jwt",
    token_for(issued=datetime.now(timezone.utc) - timedelta(hours=2)),  # expired
    token_for(secret="another-secret-that-is-long-enough-000"),          # forged
    token_for(algorithm="HS512"),                                        # unexpected algorithm
    token_for(subject="999"),                                            # unknown user
    token_for(subject="abc"),                                            # malformed subject
    jwt.encode({"sub": "1"}, SECRET, algorithm="HS256"),                 # missing exp/iat
])
def test_me_with_invalid_or_expired_token(client, token):
    register(client)
    response = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert_unauthorized(response)
    assert token not in response.text


def test_me_rejects_deactivated_account(client, users):
    register(client)
    token = login(client).json()["access_token"]
    users.rows[1] = replace(users.rows[1], is_active=False)
    response = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert_unauthorized(response)


def test_openapi_documents_bearer_security(client):
    schema = client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    assert schema["paths"]["/api/v1/users/me"]["get"]["security"] == [{"HTTPBearer": []}]
    assert "security" not in schema["paths"]["/api/v1/auth/login"]["post"]
