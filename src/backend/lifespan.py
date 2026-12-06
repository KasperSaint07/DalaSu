"""Coordinate application startup, dependency creation and shutdown."""
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from backend.database.connection_pool import create_connection_pool
from backend.dependencies.service_container import create_service_container


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    with create_connection_pool(app.state.settings) as pool:
        app.state.db = pool
        try:
            app.state.services = create_service_container(pool, app.state.settings)
            yield
        finally:
            if hasattr(app.state, "services"):
                del app.state.services
            del app.state.db
