"""PostgreSQL queries for planting seasons, always scoped to the field's owner."""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from psycopg.errors import UniqueViolation
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from backend.exceptions.domain import PlantingOverlap, ResourceNotFound
from backend.repositories.connection import transaction
from backend.repositories.field_repository import lock_field_for_write, owns_field
from backend.schemas.entities import PlantingCreate

PlantingStatus = Literal["all", "open", "closed"]


@dataclass(frozen=True)
class PlantingRecord:
    id: int
    field_id: int
    crop_id: int
    soil_id: int
    planted_on: date
    balance_start_date: date
    ended_on: date | None
    initial_depletion_mm: Decimal
    irrigation_efficiency: Decimal
    created_at: datetime
    timezone: str  # The field's time zone.


@dataclass(frozen=True)
class PlantingContext:
    """Stored values the season rules depend on, read under the field lock."""
    timezone: str
    field_capacity: Decimal
    wilting_point: Decimal
    soil_depth_m: Decimal
    root_depth_m: Decimal


SELECT = ("SELECT p.id, p.field_id, p.crop_id, p.soil_id, p.planted_on, p.balance_start_date, "
          "p.ended_on, p.initial_depletion_mm, p.irrigation_efficiency, p.created_at, f.timezone "
          "FROM plantings p JOIN fields f ON f.id = p.field_id ")
STATUS_FILTERS = {"all": "", "open": "AND p.ended_on IS NULL ",
                  "closed": "AND p.ended_on IS NOT NULL "}
# A new season is open-ended, so any season ending on or after its first day overlaps.
OVERLAP = ("SELECT 1 FROM plantings WHERE field_id = %s "
           "AND (ended_on IS NULL OR ended_on >= %s) LIMIT 1")


class PlantingRepository:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def create(self, owner_id: int, field_id: int, data: PlantingCreate,
               check: Callable[[PlantingContext], None]) -> PlantingRecord:
        """Open a season in one transaction; ``check`` raises to reject and roll back."""
        with transaction(self.pool) as conn:
            field = lock_field_for_write(conn, owner_id, field_id)
            if field is None:
                raise ResourceNotFound()
            inputs = conn.execute(
                "SELECT s.field_capacity, s.wilting_point, s.depth_m, c.root_depth_m "
                "FROM soil s CROSS JOIN crops c "
                "WHERE s.id = %s AND s.field_id = %s AND c.id = %s",
                (data.soil_id, field_id, data.crop_id)).fetchone()
            if inputs is None:
                raise ResourceNotFound()
            check(PlantingContext(field.timezone, *inputs))
            if conn.execute(OVERLAP, (field_id, data.planted_on)).fetchone() is not None:
                raise PlantingOverlap()
            try:
                planting_id = conn.execute(
                    "INSERT INTO plantings (field_id, crop_id, soil_id, planted_on, "
                    "balance_start_date, initial_depletion_mm, irrigation_efficiency) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                    (field_id, data.crop_id, data.soil_id, data.planted_on,
                     data.balance_start_date, data.initial_depletion_mm,
                     data.irrigation_efficiency)).fetchone()[0]
            except UniqueViolation as exc:
                raise PlantingOverlap() from exc
            return conn.cursor(row_factory=class_row(PlantingRecord)).execute(
                SELECT + "WHERE p.id = %s", (planting_id,)).fetchone()

    def get(self, owner_id: int, field_id: int, planting_id: int) -> PlantingRecord | None:
        with transaction(self.pool) as conn:
            return conn.cursor(row_factory=class_row(PlantingRecord)).execute(
                SELECT + "WHERE p.id = %s AND p.field_id = %s AND f.user_id = %s",
                (planting_id, field_id, owner_id)).fetchone()

    def list_after(self, owner_id: int, field_id: int, status: PlantingStatus, after_id: int,
                   limit: int) -> list[PlantingRecord] | None:
        """Seasons in id order; None when the field is missing or not owned."""
        with transaction(self.pool) as conn:
            if not owns_field(conn, owner_id, field_id):
                return None
            return conn.cursor(row_factory=class_row(PlantingRecord)).execute(
                SELECT + "WHERE p.field_id = %s AND f.user_id = %s AND p.id > %s "
                + STATUS_FILTERS[status] + "ORDER BY p.id LIMIT %s",
                (field_id, owner_id, after_id, limit)).fetchall()
