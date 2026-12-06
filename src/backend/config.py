from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def blank_as_unset(value):
    """Treat the empty .env.example placeholder as an unset secret."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DALASU_", env_file=".env", extra="ignore")

    database_url: SecretStr = SecretStr("postgresql://dalasu:dalasu@localhost:5432/dalasu")
    database_timeout_seconds: int = Field(default=3, ge=1, le=30)
    cors_origins: list[str] = []
    # Optional here so Alembic can run without it; the API refuses to start without it.
    jwt_secret_key: Annotated[Annotated[SecretStr, Field(min_length=32)] | None,
                              BeforeValidator(blank_as_unset)] = None
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=1, le=1440)
