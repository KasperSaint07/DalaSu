"""Weather domain schemas."""
from backend.schemas.base import CalendarDate, DatabaseId, EntitySchema, NonEmptyText, UtcTimestamp, database_decimal
from pydantic import model_validator
from typing import Literal, Self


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
