"""Use the same environment/.env configuration as the API."""
from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

from backend.config import Settings

settings = Settings()
url = make_url(settings.database_url.get_secret_value())
if url.drivername not in ("postgresql", "postgresql+psycopg"):
    raise ValueError("Migrations require PostgreSQL with psycopg")
url = url.set(drivername="postgresql+psycopg")

# The application uses SQL directly; revisions are authored explicitly.
if context.is_offline_mode():
    context.configure(url=url, target_metadata=None, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(
        url, poolclass=pool.NullPool,
        connect_args={"connect_timeout": settings.database_timeout_seconds},
    )
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=None)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
