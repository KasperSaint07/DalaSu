"""Own database resources for the application lifetime."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from psycopg_pool import ConnectionPool


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = app.state.settings
    # Lazy connections keep liveness available during a database outage.
    with ConnectionPool(
        settings.database_url.get_secret_value(), min_size=0, max_size=5,
        timeout=settings.database_timeout_seconds,
        kwargs={"connect_timeout": settings.database_timeout_seconds,
                "options": "-c statement_timeout=3000"},
        check=ConnectionPool.check_connection,
    ) as pool:
        app.state.db = pool
        yield
