"""Run only against an explicitly supplied, empty disposable PostgreSQL DB."""
import os
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from backend.database.model_registry import Base
from backend.modules.auth.models import User
from backend.modules.auth.schemas import UserRead


def test_migration_round_trip(monkeypatch):
    url = os.environ.get("DALASU_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set DALASU_TEST_DATABASE_URL to an empty disposable database")
    monkeypatch.setenv("DALASU_DATABASE_URL", url)
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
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
            engine = create_engine(make_url(url).set(drivername="postgresql+psycopg"))
            try:
                with engine.connect() as connection:
                    context = MigrationContext.configure(connection, opts={
                        "compare_server_default": True,
                    })
                    assert compare_metadata(context, Base.metadata) == []
                with Session(engine) as session:
                    user = User(email="test@example.com", password_hash="hash", display_name="Test")
                    session.add(user)
                    session.commit()
                    assert user.id > 0
                    assert user.language_code == "ru"
                    assert user.is_active is True
                    assert user.created_at is not None
                    assert session.scalar(select(User).where(User.id == user.id)) is user
                    projection = UserRead.model_validate(user).model_dump(mode="json")
                    assert projection["id"] == str(user.id)
                    assert projection["created_at"].endswith("Z")
                    assert "password_hash" not in projection
            finally:
                engine.dispose()
            command.upgrade(config, "head")
            assert conn.execute("SELECT count(*) FROM users").fetchone()[0] == 1
            assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0003"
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
