"""Auth HTTP behavior with an in-memory user store in place of PostgreSQL."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from fake_users import PASSWORD, REGISTRATION, SECRET, assert_unauthorized, login, register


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


def test_register_limits_display_name_to_100_characters(client):
    response = register(client, display_name="Я" * 101)
    assert response.status_code == 422
    assert response.json()["error"]["details"] == [
        {"field": "body.display_name", "message": "Invalid value"}]
    assert register(client, display_name=" " + "Я" * 100 + " ").status_code == 201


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
