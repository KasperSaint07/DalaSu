import pytest
from fastapi.testclient import TestClient

from backend.application import create_app
from backend.config import Settings
from backend.dependencies.service_dependencies import get_auth_service, get_user_service
from backend.services.auth_service import AuthService
from backend.services.password_hasher import PasswordHasher
from backend.services.token_service import TokenService
from backend.services.user_service import UserService
from fake_users import SECRET, InMemoryUsers

TEST_JWT_SECRET = "test-only-jwt-secret-0123456789abcdefghij"


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch):
    """Every backend test app gets a known signing key without reading .env."""
    monkeypatch.setenv("DALASU_JWT_SECRET_KEY", TEST_JWT_SECRET)
    return TEST_JWT_SECRET


@pytest.fixture
def users():
    return InMemoryUsers()


@pytest.fixture
def client(users):
    """An app whose auth and user services use the in-memory store instead of PostgreSQL."""
    app = create_app(Settings(_env_file=None))
    auth_service = AuthService(users, PasswordHasher(), TokenService(SECRET, "HS256", 60))
    user_service = UserService(users)
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_user_service] = lambda: user_service
    with TestClient(app) as test_client:
        yield test_client
