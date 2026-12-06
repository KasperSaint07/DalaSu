"""Seed crop catalog version fao56-kz-v1 (FAO-56 parameters).

The accompanying SQL is an immutable historical migration, also usable manually.
Alembic owns the transaction, so its standalone BEGIN/COMMIT are omitted.
"""
from pathlib import Path

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

CATALOG_VERSION = "fao56-kz-v1"


def upgrade():
    sql = (Path(__file__).resolve().parents[2] / "migrations" / "003_seed_crops.sql").read_text(
        encoding="utf-8")
    # This revision's SQL contains no procedural bodies or quoted semicolons.
    for statement in sql.split(";"):
        statement = "\n".join(
            line for line in statement.splitlines()
            if not line.lstrip().startswith("--")
        ).strip()
        if statement and statement not in {"BEGIN", "COMMIT"}:
            # op.execute wraps text(), which reads ":name" (e.g. in crop codes) as a bind
            # parameter. Escaped colons are emitted literally, online and with --sql.
            op.execute(statement.replace(":", "\\:"))


def downgrade():
    # Fails (RESTRICT) while plantings reference these crops: seasons keep their parameters.
    op.execute(f"DELETE FROM crops WHERE version = '{CATALOG_VERSION}'")
