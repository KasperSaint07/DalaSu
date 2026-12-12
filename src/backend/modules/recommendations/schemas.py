"""Recommendations domain schemas."""
from backend.schemas.base import CalendarDate, DatabaseId, EntitySchema, NonEmptyText, NonnegativeDepthMM, UtcTimestamp, database_decimal
from pydantic import JsonValue, field_validator, model_validator
from typing import Literal, Self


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
