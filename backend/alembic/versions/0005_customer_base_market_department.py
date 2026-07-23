"""add customer base market department

Revision ID: 0005_market_department
Revises: 0004_staging_source_unique
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_market_department"
down_revision: str | None = "0004_staging_source_unique"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("customer_base_snapshots", sa.Column("market_department", sa.String(255)))


def downgrade() -> None:
    op.drop_column("customer_base_snapshots", "market_department")
