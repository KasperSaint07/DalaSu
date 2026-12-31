"""Plantings domain schemas."""
from backend.schemas.base import CalendarDate, DatabaseId, Efficiency, EntitySchema, NonEmptyText, NonnegativeDepthMM, PositiveDays, PositiveDepth, UtcTimestamp, database_decimal
from pydantic import Field, model_validator
from typing import Self


CropCoefficient = database_decimal(5, 3, ge=0, le=3)


class CropCreate(EntitySchema):
    code: NonEmptyText
    name_ru: NonEmptyText
    name_kk: NonEmptyText
    kc_initial: CropCoefficient
    kc_mid: CropCoefficient
    kc_end: CropCoefficient
    initial_days: PositiveDays
    development_days: PositiveDays
    mid_days: PositiveDays
    late_days: PositiveDays
    root_depth_m: PositiveDepth
    depletion_fraction: database_decimal(4, 3, gt=0, lt=1)
    source: NonEmptyText
    version: NonEmptyText


class CropRead(CropCreate):
    id: DatabaseId
    created_at: UtcTimestamp


class PlantingCreate(EntitySchema):
    crop_id: DatabaseId
    soil_id: DatabaseId
    planted_on: CalendarDate
    # Omitted means the planting day; explicit null is invalid.
    balance_start_date: CalendarDate = Field(default_factory=lambda data: data.get("planted_on"))
    initial_depletion_mm: NonnegativeDepthMM
    irrigation_efficiency: Efficiency = 1


class PlantingUpdate(EntitySchema):
    # Closing a season is the only allowed update; the date is mandatory.
    ended_on: CalendarDate


class PlantingRead(PlantingCreate):
    id: DatabaseId
    field_id: DatabaseId
    balance_start_date: CalendarDate
    ended_on: CalendarDate | None
    created_at: UtcTimestamp

    @model_validator(mode="after")
    def validate_interval(self) -> Self:
        if self.ended_on is not None and self.ended_on < self.planted_on:
            raise ValueError("ended_on cannot precede planted_on")
        return self
