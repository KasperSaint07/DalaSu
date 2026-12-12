"""Journal domain schemas."""
from backend.schemas.base import DatabaseId, Efficiency, EntitySchema, PartialUpdateSchema, PositiveDepthMM, UtcTimestamp
from collections.abc import Mapping
from datetime import datetime, timezone
from pydantic import field_validator, model_validator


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
