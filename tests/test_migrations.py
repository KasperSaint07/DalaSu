"""Run only against an explicitly supplied, empty disposable PostgreSQL DB."""
import os
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config


def test_migration_round_trip(monkeypatch):
    url = os.environ.get("DALASU_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set DALASU_TEST_DATABASE_URL to an empty disposable database")
    monkeypatch.setenv("DALASU_DATABASE_URL", url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    with psycopg.connect(url, autocommit=True) as conn:
        def tables():
            return {row[0] for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )}

        assert not tables(), "Refusing to test against a nonempty database"
        try:
            command.upgrade(config, "head")
            expected = {"users", "crops", "fields", "soil", "plantings",
                        "weather_daily", "recommendations", "irrigation_logs",
                        "alembic_version"}
            assert tables() == expected
            conn.execute("INSERT INTO users (email, password_hash, display_name) "
                         "VALUES ('test@example.com', 'hash', 'Test')")
            command.upgrade(config, "head")
            assert conn.execute("SELECT count(*) FROM users").fetchone()[0] == 1
            assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0001"
            command.downgrade(config, "base")
            assert tables() == {"alembic_version"}
            command.upgrade(config, "head")
            assert tables() == expected
        finally:
            # Keep the initial emptiness guard outside this block: never clean
            # a database that already contained tables before the test.
            command.downgrade(config, "base")
            conn.execute("DROP TABLE IF EXISTS alembic_version")
        assert not tables()
