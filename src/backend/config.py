from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DALASU_", env_file=".env", extra="ignore")

    database_url: SecretStr = SecretStr("postgresql://dalasu:dalasu@localhost:5432/dalasu")
    database_timeout_seconds: int = Field(default=3, ge=1, le=30)
    cors_origins: list[str] = []
