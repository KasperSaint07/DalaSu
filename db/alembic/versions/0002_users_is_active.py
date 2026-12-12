"""Add users.is_active for authentication.

The accompanying SQL is an immutable historical migration, also usable manually.
Alembic owns the transaction, so its standalone BEGIN/COMMIT are omitted.
"""
from pathlib import Path

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    sql = (Path(__file__).resolve().parents[2] / "migrations" / "002_users_is_active.sql").read_text()
    # This revision's SQL contains no procedural bodies or quoted semicolons.
    for statement in sql.split(";"):
        statement = "\n".join(
            line for line in statement.splitlines()
            if not line.lstrip().startswith("--")
        ).strip()
        if statement and statement not in {"BEGIN", "COMMIT"}:
            op.execute(statement)


def downgrade():
    op.drop_column("users", "is_active")
