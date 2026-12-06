"""Entity creation, update and read schemas; common validation lives in base.py."""
from backend.schemas.base import (
    CalendarDate,
    DatabaseId,
    DisplayName,
    Efficiency,
    EntitySchema,
    LanguageCode,
    NonEmptyText,
    NonnegativeDepthMM,
    PartialUpdateSchema,
    PositiveDays,
    PositiveDepth,
    PositiveDepthMM,
    TimeZoneName,
    UtcTimestamp,
    database_decimal,
)
from collections.abc import Mapping
from datetime import datetime, timezone
from pydantic import (
    BeforeValidator,
    EmailStr,
    Field,
    JsonValue,
    SecretStr,
    StrictBool,
    field_validator,
    model_validator,
)
from typing import Annotated, Literal, Self


def normalize_email(value):
    if isinstance(value, str):
        return value.strip().lower()
    return value


NormalizedEmail = Annotated[EmailStr, BeforeValidator(normalize_email)]


Password = Annotated[SecretStr, Field(min_length=12, max_length=128)]


class UserCreate(EntitySchema):
    email: NormalizedEmail
    password: Password = Field(exclude=True, repr=False)
    display_name: DisplayName
    language_code: LanguageCode = "ru"


class LoginRequest(EntitySchema):
    email: NormalizedEmail
    # Length rules apply at registration; login only bounds the hashing input.
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)] = Field(
        exclude=True, repr=False)


class UserUpdate(PartialUpdateSchema):
    display_name: DisplayName | None = None
    language_code: LanguageCode | None = None


class UserRead(EntitySchema):
    id: DatabaseId
    email: NormalizedEmail
    display_name: NonEmptyText
    language_code: LanguageCode
    created_at: UtcTimestamp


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


class PlantingCreate(EntitySchema):
    crop_id: DatabaseId
    soil_id: DatabaseId
    planted_on: CalendarDate
    initial_depletion_mm: NonnegativeDepthMM
    irrigation_efficiency: Efficiency = 1


class PlantingUpdate(EntitySchema):
    # Closing a season is the only allowed update; the date is mandatory.
    ended_on: CalendarDate


class PlantingRead(PlantingCreate):
    id: DatabaseId
    field_id: DatabaseId
    ended_on: CalendarDate | None
    created_at: UtcTimestamp

    @model_validator(mode="after")
    def validate_interval(self) -> Self:
        if self.ended_on is not None and self.ended_on < self.planted_on:
            raise ValueError("ended_on cannot precede planted_on")
        return self


Temperature = database_decimal(6, 2, ge=-100, le=70)


class WeatherDailyCreate(EntitySchema):
    field_id: DatabaseId
    weather_date: CalendarDate
    kind: Literal["observed", "forecast"]
    source: NonEmptyText
    issued_at: UtcTimestamp
    tmin_c: Temperature
    tmax_c: Temperature
    humidity_pct: database_decimal(5, 2, ge=0, le=100)
    wind_2m_ms: database_decimal(7, 3, ge=0, le=150)
    solar_radiation_mj_m2: database_decimal(8, 3, ge=0, le=100)
    precipitation_mm: database_decimal(9, 3, ge=0, le=3000)
    et0_mm: database_decimal(8, 3, ge=0, le=100) | None = None

    @model_validator(mode="after")
    def validate_temperature_range(self) -> Self:
        if self.tmax_c < self.tmin_c:
            raise ValueError("tmax_c cannot be less than tmin_c")
        return self


class WeatherDailyRead(WeatherDailyCreate):
    id: DatabaseId
    fetched_at: UtcTimestamp


class RecommendationRequest(EntitySchema):
    start_date: CalendarDate
    days: Literal[7] = 7
    method: Literal["auto", "fao56"] = "auto"

    @field_validator("days", mode="before")
    @classmethod
    def require_integer_days(cls, value):
        if type(value) is not int:
            raise ValueError("days must be the integer 7")
        return value


class RecommendationCreate(EntitySchema):
    planting_id: DatabaseId
    field_id: DatabaseId
    weather_id: DatabaseId
    target_date: CalendarDate
    model_version: NonEmptyText
    method: Literal["fao56", "hybrid"]
    fallback_reason: Literal["ndvi_missing", "ndvi_stale", "hybrid_unavailable"] | None = None
    irrigation_mm: NonnegativeDepthMM
    depletion_mm: NonnegativeDepthMM
    effective_precipitation_mm: NonnegativeDepthMM
    etc_mm: database_decimal(8, 3, ge=0)
    explanation: NonEmptyText
    input_snapshot: dict[str, JsonValue]

    @model_validator(mode="after")
    def validate_fallback(self) -> Self:
        if self.method == "hybrid" and self.fallback_reason is not None:
            raise ValueError("Successful hybrid calculations cannot have a fallback reason")
        return self


class RecommendationRecord(RecommendationCreate):
    id: DatabaseId
    generated_at: UtcTimestamp


class IrrigationLogCreate(EntitySchema):
    occurred_at: UtcTimestamp
    applied_mm: PositiveDepthMM
    # Omitted means use the planting's efficiency; explicit null is invalid.
    efficiency: Efficiency | None = None
    recommendation_id: DatabaseId | None = None
    notes: str | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_efficiency(cls, values):
        if isinstance(values, Mapping) and "efficiency" in values and values["efficiency"] is None:
            raise ValueError("efficiency cannot be null")
        return values

    @field_validator("occurred_at")
    @classmethod
    def reject_future_event(cls, value):
        if value > datetime.now(timezone.utc):
            raise ValueError("occurred_at cannot be in the future")
        return value


class IrrigationLogUpdate(PartialUpdateSchema):
    nullable_fields = frozenset({"notes", "recommendation_id"})
    occurred_at: UtcTimestamp | None = None
    applied_mm: PositiveDepthMM | None = None
    efficiency: Efficiency | None = None
    recommendation_id: DatabaseId | None = None
    notes: str | None = None

    @field_validator("occurred_at")
    @classmethod
    def reject_future_event(cls, value):
        if value is not None and value > datetime.now(timezone.utc):
            raise ValueError("occurred_at cannot be in the future")
        return value


class IrrigationLogRead(IrrigationLogCreate):
    id: DatabaseId
    planting_id: DatabaseId
    efficiency: Efficiency
    created_at: UtcTimestamp
