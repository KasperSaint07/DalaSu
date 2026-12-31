"""PostgreSQL queries for fields and their soil versions, always scoped to the owner."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from psycopg import Connection
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from backend.exceptions.domain import FieldArchived
from backend.repositories.connection import transaction
from backend.schemas.entities import FieldCreate, SoilCreate


@dataclass(frozen=True)
class FieldRecord:
    id: int
    name: str
    area_ha: Decimal
    latitude: Decimal
    longitude: Decimal
    elevation_m: Decimal | None
    timezone: str
    archived_at: datetime | None
    created_at: datetime


@dataclass(frozen=True)
class SoilRecord:
    id: int
    field_id: int
    texture: str
    field_capacity: Decimal
    wilting_point: Decimal
    depth_m: Decimal
    source: str
    sampled_on: date | None
    created_at: datetime


FIELD_COLUMNS = ("id, name, area_ha, latitude, longitude, elevation_m, timezone, "
                 "archived_at, created_at")
SOIL_COLUMNS = ("id, field_id, texture, field_capacity, wilting_point, depth_m, source, "
                "sampled_on, created_at")


def owns_field(conn: Connection, owner_id: int, field_id: int) -> bool:
    return conn.execute("SELECT 1 FROM fields WHERE id = %s AND user_id = %s",
                        (field_id, owner_id)).fetchone() is not None


def lock_field_for_write(conn: Connection, owner_id: int, field_id: int) -> FieldRecord | None:
    """Lock the owned field until the transaction ends; every nested write starts here.

    Returns None when the field is missing or not owned; raises FieldArchived.
    """
    field = conn.cursor(row_factory=class_row(FieldRecord)).execute(
        f"SELECT {FIELD_COLUMNS} FROM fields WHERE id = %s AND user_id = %s FOR UPDATE",
        (field_id, owner_id)).fetchone()
    if field is not None and field.archived_at is not None:
        raise FieldArchived()
    return field


class FieldRepository:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def create(self, owner_id: int, data: FieldCreate) -> FieldRecord:
        with transaction(self.pool) as conn:
            return conn.cursor(row_factory=class_row(FieldRecord)).execute(
                "INSERT INTO fields (user_id, name, area_ha, latitude, longitude, elevation_m, "
                f"timezone) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING {FIELD_COLUMNS}",
                (owner_id, data.name, data.area_ha, data.latitude, data.longitude,
                 data.elevation_m, data.timezone)).fetchone()

    def get(self, owner_id: int, field_id: int) -> FieldRecord | None:
        with transaction(self.pool) as conn:
            return conn.cursor(row_factory=class_row(FieldRecord)).execute(
                f"SELECT {FIELD_COLUMNS} FROM fields WHERE id = %s AND user_id = %s",
                (field_id, owner_id)).fetchone()

    def list_after(self, owner_id: int, archived: bool, after_id: int,
                   limit: int) -> list[FieldRecord]:
        with transaction(self.pool) as conn:
            return conn.cursor(row_factory=class_row(FieldRecord)).execute(
                f"SELECT {FIELD_COLUMNS} FROM fields WHERE user_id = %s "
                "AND (archived_at IS NOT NULL) = %s AND id > %s ORDER BY id LIMIT %s",
                (owner_id, archived, after_id, limit)).fetchall()

    def create_soil(self, owner_id: int, field_id: int, data: SoilCreate) -> SoilRecord | None:
        """Add a soil version; None when the field is missing or not owned."""
        with transaction(self.pool) as conn:
            if lock_field_for_write(conn, owner_id, field_id) is None:
                return None
            return conn.cursor(row_factory=class_row(SoilRecord)).execute(
                "INSERT INTO soil (field_id, texture, field_capacity, wilting_point, depth_m, "
                f"source, sampled_on) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING {SOIL_COLUMNS}",
                (field_id, data.texture, data.field_capacity, data.wilting_point, data.depth_m,
                 data.source, data.sampled_on)).fetchone()

    def list_soil_after(self, owner_id: int, field_id: int, after_id: int,
                        limit: int) -> list[SoilRecord] | None:
        """Soil versions in id order; None when the field is missing or not owned."""
        with transaction(self.pool) as conn:
            if not owns_field(conn, owner_id, field_id):
                return None
            return conn.cursor(row_factory=class_row(SoilRecord)).execute(
                f"SELECT {SOIL_COLUMNS} FROM soil WHERE field_id = %s AND id > %s "
                "ORDER BY id LIMIT %s", (field_id, after_id, limit)).fetchall()
