"""Plantings domain models."""
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.base import Base


class Crop(Base):
    __tablename__ = 'crops'
    __table_args__ = (
        CheckConstraint('kc_initial BETWEEN 0 AND 3'),
        CheckConstraint('kc_mid BETWEEN 0 AND 3'),
        CheckConstraint('kc_end BETWEEN 0 AND 3'),
        CheckConstraint('initial_days > 0'),
        CheckConstraint('development_days > 0'),
        CheckConstraint('mid_days > 0'),
        CheckConstraint('late_days > 0'),
        CheckConstraint('root_depth_m > 0'),
        CheckConstraint('depletion_fraction > 0 AND depletion_fraction < 1'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name_ru: Mapped[str] = mapped_column(Text)
    name_kk: Mapped[str] = mapped_column(Text)
    kc_initial: Mapped[Decimal] = mapped_column(Numeric(5, 3))
    kc_mid: Mapped[Decimal] = mapped_column(Numeric(5, 3))
    kc_end: Mapped[Decimal] = mapped_column(Numeric(5, 3))
    initial_days: Mapped[int] = mapped_column(Integer)
    development_days: Mapped[int] = mapped_column(Integer)
    mid_days: Mapped[int] = mapped_column(Integer)
    late_days: Mapped[int] = mapped_column(Integer)
    root_depth_m: Mapped[Decimal] = mapped_column(Numeric(5, 3))
    depletion_fraction: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    source: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))


class Planting(Base):
    __tablename__ = 'plantings'
    __table_args__ = (
        ForeignKeyConstraint(['field_id'], ['fields.id'], ondelete="RESTRICT"),
        ForeignKeyConstraint(['crop_id'], ['crops.id'], ondelete="RESTRICT"),
        ForeignKeyConstraint(['soil_id', 'field_id'], ['soil.id', 'soil.field_id'], ondelete="RESTRICT"),
        CheckConstraint('ended_on >= planted_on'),
        CheckConstraint('balance_start_date >= planted_on'),
        CheckConstraint('initial_depletion_mm >= 0'),
        CheckConstraint('irrigation_efficiency > 0 AND irrigation_efficiency <= 1'),
        UniqueConstraint('id', 'field_id'),
        UniqueConstraint('field_id', 'planted_on'),
        Index('plantings_open_field_idx', 'field_id', unique=True, postgresql_where=text('ended_on IS NULL')),
        Index('plantings_crop_idx', 'crop_id'),
        Index('plantings_soil_idx', 'soil_id', 'field_id'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    field_id: Mapped[int] = mapped_column(BigInteger)
    crop_id: Mapped[int] = mapped_column(BigInteger)
    soil_id: Mapped[int] = mapped_column(BigInteger)
    planted_on: Mapped[date] = mapped_column(Date)
    ended_on: Mapped[date | None] = mapped_column(Date)
    initial_depletion_mm: Mapped[Decimal] = mapped_column(Numeric(9, 3))
    irrigation_efficiency: Mapped[Decimal] = mapped_column(Numeric(4, 3), server_default=text('1'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))
    balance_start_date: Mapped[date] = mapped_column(Date)
