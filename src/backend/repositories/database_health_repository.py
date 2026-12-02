"""PostgreSQL queries and translation of driver failures."""
from psycopg import Error
from psycopg_pool import ConnectionPool, PoolTimeout

from backend.exceptions.domain import DatabaseUnavailable


class DatabaseHealthRepository:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def check_database(self) -> None:
        try:
            with self.pool.connection() as conn:
                conn.execute("SELECT 1 FROM users LIMIT 0")
        except (Error, PoolTimeout) as exc:
            raise DatabaseUnavailable() from exc
