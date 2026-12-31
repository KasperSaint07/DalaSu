"""Add plantings.balance_start_date, backfilled with planted_on.

The accompanying SQL is an immutable historical migration, also usable manually.
Alembic owns the transaction, so its standalone BEGIN/COMMIT are omitted.
"""
from pathlib import Path

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    sql = (Path(__file__).resolve().parents[2] / "migrations" /
           "004_plantings_balance_start_date.sql").read_text(encoding="utf-8")
    # This revision's SQL contains no procedural bodies or quoted semicolons.
    for statement in sql.split(";"):
        statement = "\n".join(
            line for line in statement.splitlines()
            if not line.lstrip().startswith("--")
        ).strip()
        if statement and statement not in {"BEGIN", "COMMIT"}:
            op.execute(statement)


def downgrade():
    # Dropping the column also drops its CHECK constraint.
    op.drop_column("plantings", "balance_start_date")
