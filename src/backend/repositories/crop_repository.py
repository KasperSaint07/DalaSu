"""PostgreSQL queries for the shared, read-only crop catalog."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from psycopg import Error
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool, PoolTimeout

from backend.exceptions.domain import DatabaseUnavailable


@dataclass(frozen=True)
class CropRecord:
    id: int
    code: str
    name_ru: str
    name_kk: str
    kc_initial: Decimal
    kc_mid: Decimal
    kc_end: Decimal
    initial_days: int
    development_days: int
    mid_days: int
    late_days: int
    root_depth_m: Decimal
    depletion_fraction: Decimal
    source: str
    version: str
    created_at: datetime


COLUMNS = ("id, code, name_ru, name_kk, kc_initial, kc_mid, kc_end, initial_days, "
           "development_days, mid_days, late_days, root_depth_m, depletion_fraction, "
           "source, version, created_at")


class CropRepository:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def list_after(self, after_id: int, limit: int) -> list[CropRecord]:
        """Crops with id > after_id in id order (keyset pagination), at most ``limit``."""
        try:
            with self.pool.connection() as conn:
                cursor = conn.cursor(row_factory=class_row(CropRecord))
                cursor.execute(f"SELECT {COLUMNS} FROM crops WHERE id > %s ORDER BY id LIMIT %s",
                               (after_id, limit))
                return cursor.fetchall()
        except (Error, PoolTimeout) as exc:
            raise DatabaseUnavailable() from exc
