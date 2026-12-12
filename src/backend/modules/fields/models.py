"""Fields domain models."""
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKeyConstraint, Identity, Index, Numeric, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.base import Base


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
