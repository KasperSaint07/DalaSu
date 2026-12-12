"""Weather domain models."""
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKeyConstraint, Identity, Index, Numeric, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.base import Base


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
