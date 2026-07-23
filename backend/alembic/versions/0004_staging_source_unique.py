"""include source type in staging row uniqueness

Revision ID: 0004_staging_source_unique
Revises: 0003_staging_row_uniqueness
Create Date: 2026-07-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004_staging_source_unique"
down_revision: str | None = "0003_staging_row_uniqueness"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("uq_staging_batch_source_row", "import_staging_rows", type_="unique")
    op.create_unique_constraint(
        "uq_staging_batch_source_row",
        "import_staging_rows",
        ["batch_id", "source_type", "source_row_number"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_staging_batch_source_row", "import_staging_rows", type_="unique")
    op.create_unique_constraint(
        "uq_staging_batch_source_row",
        "import_staging_rows",
        ["batch_id", "source_row_number"],
    )
