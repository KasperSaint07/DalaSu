"""User repository: driver-error translation offline, SQL against a disposable DB."""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import OperationalError
from psycopg.errors import UniqueViolation
from psycopg_pool import ConnectionPool

from backend.exceptions.domain import DatabaseUnavailable, EmailAlreadyExists
from backend.repositories.user_repository import UserRepository


class FailingPool:
    def __init__(self, failure):
        self.failure = failure

    @contextmanager
    def connection(self):
        pool = self

        class Cursor:
            def execute(self, sql, params):
                raise pool.failure

        class Connection:
            def cursor(self, row_factory=None):
                return Cursor()

        yield Connection()


def test_unique_violation_becomes_email_exists():
    failure = UniqueViolation("private detail")
    with pytest.raises(EmailAlreadyExists) as result:
        UserRepository(FailingPool(failure)).create("a@example.com", "hash", "A", "ru")
    assert result.value.__cause__ is failure


@pytest.mark.parametrize("call", [
    lambda repo: repo.create("a@example.com", "hash", "A", "ru"),
    lambda repo: repo.get_by_email("a@example.com"),
    lambda repo: repo.get_by_id(1),
])
def test_driver_failures_become_database_unavailable(call):
    with pytest.raises(DatabaseUnavailable):
        call(UserRepository(FailingPool(OperationalError("private"))))


def test_user_repository_against_postgresql(monkeypatch):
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
            repo = UserRepository(pool)
            created = repo.create("farmer@example.com", "$argon2id$hash", "Алия", "kk")
            assert created.id > 0 and created.is_active is True
            assert created.created_at.tzinfo is not None
            assert repo.get_by_email("farmer@example.com") == created
            assert repo.get_by_id(created.id) == created
            assert repo.get_by_email("nobody@example.com") is None
            assert repo.get_by_id(created.id + 1000) is None
            with pytest.raises(EmailAlreadyExists):
                repo.create("farmer@example.com", "$argon2id$other", "Other", "ru")
    finally:
        command.downgrade(config, "base")
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute("DROP TABLE IF EXISTS alembic_version")
