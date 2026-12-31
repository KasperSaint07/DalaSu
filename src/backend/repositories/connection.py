"""Borrow a pooled connection as one transaction and translate driver failures."""
from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection, Error
from psycopg_pool import ConnectionPool, PoolTimeout

from backend.exceptions.domain import DatabaseUnavailable


@contextmanager
def transaction(pool: ConnectionPool) -> Iterator[Connection]:
    """Commit on success, roll back on any exception; domain exceptions pass through."""
    try:
        with pool.connection() as conn:
            yield conn
    except (Error, PoolTimeout) as exc:
        raise DatabaseUnavailable() from exc
