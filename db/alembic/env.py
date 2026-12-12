"""Use the same environment/.env configuration as the API."""
from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

from backend.config import Settings
from backend.database.model_registry import Base

settings = Settings()
url = make_url(settings.database_url.get_secret_value())
if url.drivername not in ("postgresql", "postgresql+psycopg"):
    raise ValueError("Migrations require PostgreSQL with psycopg")
url = url.set(drivername="postgresql+psycopg")

# Entity metadata supports drift checks and future migration generation.
if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(
        url, poolclass=pool.NullPool,
        connect_args={"connect_timeout": settings.database_timeout_seconds},
    )
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
