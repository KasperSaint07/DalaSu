"""Token, hashing and settings rules, independent of HTTP and PostgreSQL."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.application import create_app
from backend.config import Settings
from backend.exceptions.domain import InvalidCredentials, NotAuthenticated
from backend.services.auth_service import AuthService
from backend.services.password_hasher import PasswordHasher
from backend.services.token_service import TokenService

SECRET = "service-test-jwt-secret-0123456789abcdef"


def test_token_round_trip_and_expiry():
    service = TokenService(SECRET, "HS256", 60)
    issued = service.issue(42)
    assert issued.expires_in == 3600
    assert service.user_id(issued.access_token) == 42
    # Issued 61 minutes ago with a 60-minute lifetime: verification uses the real clock.
    past = datetime.now(timezone.utc) - timedelta(minutes=61)
    stale = TokenService(SECRET, "HS256", 60, now=lambda: past).issue(42)
    with pytest.raises(NotAuthenticated):
        service.user_id(stale.access_token)


def test_password_hashes_are_salted_argon2():
    hasher = PasswordHasher()
    first, second = hasher.hash("correct-horse-battery"), hasher.hash("correct-horse-battery")
    assert first != second and first.startswith("$argon2")
    assert hasher.verify("correct-horse-battery", first)
    assert not hasher.verify("wrong-horse-battery", first)


def test_unknown_email_still_runs_password_check():
    calls = []

    class CountingHasher(PasswordHasher):
        def verify_dummy(self, password):
            calls.append(password)
            super().verify_dummy(password)

    class NoUsers:
        def get_by_email(self, email):
            return None

    service = AuthService(NoUsers(), CountingHasher(), TokenService(SECRET, "HS256", 60))
    with pytest.raises(InvalidCredentials):
        service.login("nobody@example.com", "some-password-123")
    assert calls == ["some-password-123"]


def test_secret_settings(monkeypatch):
    monkeypatch.delenv("DALASU_JWT_SECRET_KEY")
    assert Settings(_env_file=None).jwt_secret_key is None
    assert Settings(_env_file=None, jwt_secret_key="  ").jwt_secret_key is None
    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret_key="too-short")
    settings = Settings(_env_file=None, jwt_secret_key="x" * 32)
    assert "x" * 32 not in repr(settings)


def test_api_refuses_to_start_without_secret(monkeypatch):
    monkeypatch.delenv("DALASU_JWT_SECRET_KEY")
    with pytest.raises(RuntimeError, match="DALASU_JWT_SECRET_KEY"):
        with TestClient(create_app(Settings(_env_file=None))):
            pass
