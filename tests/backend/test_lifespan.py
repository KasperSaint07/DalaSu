"""Resource cleanup must work even if startup or request serving fails."""
import asyncio
import importlib

import pytest

from backend.application import create_app
from backend.config import Settings

lifecycle = importlib.import_module("backend.lifespan")


@pytest.mark.parametrize("fail_during_startup", [False, True])
def test_pool_and_app_state_are_cleaned_on_failure(monkeypatch, fail_during_startup):
    real_create_pool = lifecycle.create_connection_pool
    pools = []

    def capture_pool(settings):
        pool = real_create_pool(settings)
        pools.append(pool)
        return pool

    def broken_container(pool, settings):
        raise RuntimeError("startup failed")

    monkeypatch.setattr(lifecycle, "create_connection_pool", capture_pool)
    if fail_during_startup:
        monkeypatch.setattr(lifecycle, "create_service_container", broken_container)
    app = create_app(Settings(_env_file=None))

    async def run():
        async with lifecycle.lifespan(app):
            assert not app.state.db.closed
            raise RuntimeError("serving failed")

    with pytest.raises(RuntimeError, match="startup failed|serving failed"):
        asyncio.run(run())
    assert pools[0].closed
    assert not hasattr(app.state, "db")
    assert not hasattr(app.state, "services")
