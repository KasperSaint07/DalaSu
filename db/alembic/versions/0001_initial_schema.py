"""Create the initial eight application tables.

The accompanying SQL is an immutable historical migration, also usable manually.
Alembic owns the transaction, so its standalone BEGIN/COMMIT are omitted.
"""
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    sql = (Path(__file__).resolve().parents[2] / "migrations" / "001_initial_schema.sql").read_text()
    # This revision's SQL contains no procedural bodies or quoted semicolons.
    for statement in sql.split(";"):
        statement = "\n".join(
            line for line in statement.splitlines()
            if not line.lstrip().startswith("--")
        ).strip()
        if statement and statement not in {"BEGIN", "COMMIT"}:
            op.execute(statement)


def downgrade():
    for table in (
        "irrigation_logs", "recommendations", "weather_daily", "plantings",
        "soil", "fields", "crops", "users",
    ):
        op.drop_table(table)
