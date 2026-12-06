"""SQLAlchemy models for the application schema, with foreign keys declared inline."""
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from typing import Any


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    __table_args__ = (
        CheckConstraint("btrim(email) <> '' AND email = lower(btrim(email))"),
        CheckConstraint("btrim(password_hash) <> ''"),
        CheckConstraint("btrim(display_name) <> ''"),
        CheckConstraint("language_code IN ('ru', 'kk')"),
        UniqueConstraint('email'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    email: Mapped[str] = mapped_column(Text)
    password_hash: Mapped[str] = mapped_column(Text)
    display_name: Mapped[str] = mapped_column(Text)
    language_code: Mapped[str] = mapped_column(Text, server_default=text("'ru'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text('true'))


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


class Field(Base):
    __tablename__ = 'fields'
    __table_args__ = (
        ForeignKeyConstraint(['user_id'], ['users.id'], ondelete="RESTRICT"),
        CheckConstraint("btrim(name) <> ''"),
        CheckConstraint('area_ha > 0'),
        CheckConstraint('latitude BETWEEN -90 AND 90'),
        CheckConstraint('longitude BETWEEN -180 AND 180'),
        Index('fields_user_idx', 'user_id'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(Text)
    area_ha: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6))
    elevation_m: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    timezone: Mapped[str] = mapped_column(Text, server_default=text("'Asia/Almaty'"))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))


class Soil(Base):
    __tablename__ = 'soil'
    __table_args__ = (
        ForeignKeyConstraint(['field_id'], ['fields.id'], ondelete="RESTRICT"),
        CheckConstraint('field_capacity > 0 AND field_capacity <= 1'),
        CheckConstraint('wilting_point >= 0 AND wilting_point < field_capacity'),
        CheckConstraint('depth_m > 0'),
        UniqueConstraint('id', 'field_id'),
        Index('soil_field_idx', 'field_id', text('created_at DESC')),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    field_id: Mapped[int] = mapped_column(BigInteger)
    texture: Mapped[str] = mapped_column(Text)
    field_capacity: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    wilting_point: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    depth_m: Mapped[Decimal] = mapped_column(Numeric(5, 3))
    source: Mapped[str] = mapped_column(Text)
    sampled_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))


class Planting(Base):
    __tablename__ = 'plantings'
    __table_args__ = (
        ForeignKeyConstraint(['field_id'], ['fields.id'], ondelete="RESTRICT"),
        ForeignKeyConstraint(['crop_id'], ['crops.id'], ondelete="RESTRICT"),
        ForeignKeyConstraint(['soil_id', 'field_id'], ['soil.id', 'soil.field_id'], ondelete="RESTRICT"),
        CheckConstraint('ended_on >= planted_on'),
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


class WeatherDaily(Base):
    __tablename__ = 'weather_daily'
    __table_args__ = (
        ForeignKeyConstraint(['field_id'], ['fields.id'], ondelete="RESTRICT"),
        CheckConstraint("kind IN ('observed', 'forecast')"),
        CheckConstraint('tmin_c BETWEEN -100 AND 70'),
        CheckConstraint('tmax_c BETWEEN tmin_c AND 70'),
        CheckConstraint('humidity_pct BETWEEN 0 AND 100'),
        CheckConstraint('wind_2m_ms BETWEEN 0 AND 150'),
        CheckConstraint('solar_radiation_mj_m2 BETWEEN 0 AND 100'),
        CheckConstraint('precipitation_mm BETWEEN 0 AND 3000'),
        CheckConstraint('et0_mm BETWEEN 0 AND 100'),
        UniqueConstraint('field_id', 'weather_date', 'source', 'kind', 'issued_at'),
        UniqueConstraint('id', 'field_id', 'weather_date'),
        Index('weather_daily_lookup_idx', 'field_id', 'weather_date', text('issued_at DESC')),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    field_id: Mapped[int] = mapped_column(BigInteger)
    weather_date: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))
    tmin_c: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    tmax_c: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    humidity_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    wind_2m_ms: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    solar_radiation_mj_m2: Mapped[Decimal] = mapped_column(Numeric(8, 3))
    precipitation_mm: Mapped[Decimal] = mapped_column(Numeric(9, 3))
    et0_mm: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))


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


class IrrigationLog(Base):
    __tablename__ = 'irrigation_logs'
    __table_args__ = (
        ForeignKeyConstraint(['planting_id'], ['plantings.id'], ondelete="RESTRICT"),
        ForeignKeyConstraint(['recommendation_id', 'planting_id'], ['recommendations.id', 'recommendations.planting_id'], ondelete="RESTRICT"),
        CheckConstraint('applied_mm > 0'),
        CheckConstraint('efficiency > 0 AND efficiency <= 1'),
        Index('irrigation_logs_planting_time_idx', 'planting_id', 'occurred_at'),
        Index('irrigation_logs_recommendation_idx', 'recommendation_id', 'planting_id'),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    planting_id: Mapped[int] = mapped_column(BigInteger)
    recommendation_id: Mapped[int | None] = mapped_column(BigInteger)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    applied_mm: Mapped[Decimal] = mapped_column(Numeric(9, 3))
    efficiency: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text('now()'))
