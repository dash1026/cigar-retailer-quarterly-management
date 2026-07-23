"""add staging row source uniqueness

Revision ID: 0003_staging_row_uniqueness
Revises: 0002_database_sessions
Create Date: 2026-07-08
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_staging_row_uniqueness"
down_revision: str | None = "0002_database_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_staging_batch_source_row",
        "import_staging_rows",
        ["batch_id", "source_row_number"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_staging_batch_source_row", "import_staging_rows", type_="unique")
