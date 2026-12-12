"""Fields domain schemas."""
from backend.schemas.base import CalendarDate, DatabaseId, EntitySchema, NonEmptyText, PartialUpdateSchema, PositiveDepth, TimeZoneName, UtcTimestamp, database_decimal
from datetime import timezone
from pydantic import StrictBool, model_validator
from typing import Self


class FieldCreate(EntitySchema):
    name: NonEmptyText
    area_ha: database_decimal(12, 4, gt=0)
    latitude: database_decimal(9, 6, ge=-90, le=90)
    longitude: database_decimal(9, 6, ge=-180, le=180)
    elevation_m: database_decimal(8, 2) | None = None
    timezone: TimeZoneName = "Asia/Almaty"


class FieldUpdate(PartialUpdateSchema):
    name: NonEmptyText | None = None
    archived: StrictBool | None = None


class FieldRead(FieldCreate):
    id: DatabaseId
    archived_at: UtcTimestamp | None
    created_at: UtcTimestamp


class SoilCreate(EntitySchema):
    texture: NonEmptyText
    field_capacity: database_decimal(5, 4, gt=0, le=1)
    wilting_point: database_decimal(5, 4, ge=0, lt=1)
    depth_m: PositiveDepth
    source: NonEmptyText
    sampled_on: CalendarDate | None = None

    @model_validator(mode="after")
    def validate_water_content(self) -> Self:
        if self.wilting_point >= self.field_capacity:
            raise ValueError("wilting_point must be less than field_capacity")
        return self


class SoilRead(SoilCreate):
    id: DatabaseId
    field_id: DatabaseId
    created_at: UtcTimestamp
