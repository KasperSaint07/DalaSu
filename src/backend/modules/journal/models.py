"""Journal domain models."""
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Numeric, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.base import Base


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
