"""Auth domain models."""
from datetime import datetime
from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, Identity, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.base import Base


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
