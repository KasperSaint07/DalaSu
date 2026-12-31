import os
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from backend import lifespan as lifecycle
from backend.application import create_app
from backend.config import Settings
from backend.dependencies.service_container import create_service_container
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


@pytest.fixture
def migrated_pool(monkeypatch):
    """A pool on an explicitly supplied empty database, upgraded to head and cleaned up."""
    url = os.environ.get("DALASU_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set DALASU_TEST_DATABASE_URL to an empty disposable database")
    monkeypatch.setenv("DALASU_DATABASE_URL", url)
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    with psycopg.connect(url, autocommit=True) as conn:
        assert not conn.execute(
            "SELECT 1 FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall(), "Refusing to test against a nonempty database"
    command.upgrade(config, "head")
    try:
        with ConnectionPool(url, min_size=0, max_size=1) as pool:
            yield pool
    finally:
        command.downgrade(config, "base")
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute("DROP TABLE IF EXISTS alembic_version")


class FixedClock:
    """An injectable clock; tests move ``now`` instead of depending on the real date."""

    def __init__(self):
        self.now = datetime(2026, 6, 1, 7, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return FixedClock()


@pytest.fixture
def start_api(migrated_pool, clock, monkeypatch):
    """Start full apps on the migrated test database, each with its own connection pool."""
    monkeypatch.setattr(lifecycle, "create_service_container",
                        partial(create_service_container, clock=clock))

    @contextmanager
    def start():
        settings = Settings(_env_file=None, database_url=migrated_pool.conninfo)
        with TestClient(create_app(settings)) as test_client:
            yield test_client
    return start


@pytest.fixture
def api(start_api):
    with start_api() as test_client:
        yield test_client
