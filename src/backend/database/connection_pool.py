"""Create a pool; connections are borrowed for individual database operations."""
from psycopg_pool import ConnectionPool

from backend.config import Settings


def create_connection_pool(settings: Settings) -> ConnectionPool:
    return ConnectionPool(
        settings.database_url.get_secret_value(), min_size=0, max_size=5,
        timeout=settings.database_timeout_seconds,
        kwargs={"connect_timeout": settings.database_timeout_seconds,
                "options": "-c statement_timeout=3000"},
        check=ConnectionPool.check_connection,
        open=False,
    )
