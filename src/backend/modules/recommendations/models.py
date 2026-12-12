"""Recommendations domain models."""
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKeyConstraint, Identity, Index, Numeric, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from typing import Any
from backend.database.base import Base


class Recommendation(Base):
    __tablename__ = 'recommendations'
    __table_args__ = (
        ForeignKeyConstraint(['planting_id', 'field_id'], ['plantings.id', 'plantings.field_id'], ondelete="RESTRICT"),
        ForeignKeyConstraint(['weather_id', 'field_id', 'target_date'], ['weather_daily.id', 'weather_daily.field_id', 'weather_daily.weather_date'], ondelete="RESTRICT"),
        CheckConstraint("method IN ('fao56', 'hybrid')"),
        CheckConstraint('irrigation_mm >= 0'),
        CheckConstraint('depletion_mm >= 0'),
        CheckConstraint('effective_precipitation_mm >= 0'),
        CheckConstraint('etc_mm >= 0'),
        CheckConstraint("jsonb_typeof(input_snapshot) = 'object'"),
        UniqueConstraint('id', 'planting_id'),
        Index('recommendations_planting_date_idx', 'planting_id', 'target_date', text('generated_at DESC'), text('id DESC')),
        Index('recommendations_weather_idx', 'weather_id', 'field_id', 'target_date'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    planting_id: Mapped[int] = mapped_column(BigInteger)
    field_id: Mapped[int] = mapped_column(BigInteger)
    weather_id: Mapped[int] = mapped_column(BigInteger)
    target_date: Mapped[date] = mapped_column(Date)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))
    model_version: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(Text)
    fallback_reason: Mapped[str | None] = mapped_column(Text)
    irrigation_mm: Mapped[Decimal] = mapped_column(Numeric(9, 3))
    depletion_mm: Mapped[Decimal] = mapped_column(Numeric(9, 3))
    effective_precipitation_mm: Mapped[Decimal] = mapped_column(Numeric(9, 3))
    etc_mm: Mapped[Decimal] = mapped_column(Numeric(8, 3))
    explanation: Mapped[str] = mapped_column(Text)
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
