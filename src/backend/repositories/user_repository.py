"""PostgreSQL queries for user accounts and translation of driver failures."""
from dataclasses import dataclass
from datetime import datetime

from psycopg import Error, sql
from psycopg.errors import UniqueViolation
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool, PoolTimeout

from backend.exceptions.domain import DatabaseUnavailable, EmailAlreadyExists


@dataclass(frozen=True)
class UserRecord:
    """A stored account, including its password hash; never return it over HTTP."""
    id: int
    email: str
    password_hash: str
    display_name: str
    language_code: str
    is_active: bool
    created_at: datetime


COLUMNS = "id, email, password_hash, display_name, language_code, is_active, created_at"
# Only these columns may change through the profile update; never email/hash/is_active.
PROFILE_COLUMNS = ("display_name", "language_code")


class UserRepository:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def create(self, email: str, password_hash: str, display_name: str,
               language_code: str) -> UserRecord:
        try:
            with self.pool.connection() as conn:
                cursor = conn.cursor(row_factory=class_row(UserRecord))
                cursor.execute(
                    "INSERT INTO users (email, password_hash, display_name, language_code) "
                    f"VALUES (%s, %s, %s, %s) RETURNING {COLUMNS}",
                    (email, password_hash, display_name, language_code),
                )
                return cursor.fetchone()
        except UniqueViolation as exc:
            raise EmailAlreadyExists() from exc
        except (Error, PoolTimeout) as exc:
            raise DatabaseUnavailable() from exc

    def get_by_email(self, email: str) -> UserRecord | None:
        return self._fetch_one(f"SELECT {COLUMNS} FROM users WHERE email = %s", (email,))

    def get_by_id(self, user_id: int) -> UserRecord | None:
        return self._fetch_one(f"SELECT {COLUMNS} FROM users WHERE id = %s", (user_id,))

    def update_profile(self, user_id: int, changes: dict[str, str]) -> UserRecord | None:
        """Apply profile changes; None when the user no longer exists."""
        unknown = set(changes) - set(PROFILE_COLUMNS)
        if not changes or unknown:
            raise ValueError(f"Unsupported profile columns: {sorted(unknown)}")
        assignments = sql.SQL(", ").join(
            sql.SQL("{} = {}").format(sql.Identifier(column), sql.Placeholder(column))
            for column in PROFILE_COLUMNS if column in changes
        )
        query = sql.SQL("UPDATE users SET {} WHERE id = {} RETURNING {}").format(
            assignments, sql.Placeholder("user_id"), sql.SQL(COLUMNS))
        return self._fetch_one(query, {**changes, "user_id": user_id})

    def _fetch_one(self, query, params) -> UserRecord | None:
        try:
            with self.pool.connection() as conn:
                cursor = conn.cursor(row_factory=class_row(UserRecord))
                cursor.execute(query, params)
                return cursor.fetchone()
        except (Error, PoolTimeout) as exc:
            raise DatabaseUnavailable() from exc
