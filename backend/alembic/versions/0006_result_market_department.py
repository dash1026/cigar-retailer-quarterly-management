"""add complete result matching fields

Revision ID: 0006_result_market_department
Revises: 0005_market_department
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_result_market_department"
down_revision: str | None = "0005_market_department"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DECIMAL_FIELDS = [
    "original_total_score",
    "purchase_quantity",
    "purchase_quantity_score",
    "tasting_area",
    "tasting_area_score",
    "domestic_mid_high_purchase_amount",
    "domestic_mid_high_amount_score",
    "operating_specification_count",
    "operating_specification_score",
    "display_area",
    "display_area_score",
    "has_display_area_score",
    "storage_facility_score",
    "purchase_amount",
    "purchase_amount_score",
    "professional_ability_score",
    "integrity_score",
    "four_indicator_score_total",
    "business_weighted_score",
    "final_score",
]


def upgrade() -> None:
    for field in DECIMAL_FIELDS:
        op.alter_column(
            "cigar_grade_records",
            field,
            type_=sa.Numeric(24, 12),
            existing_type=sa.Numeric(18, 6),
            postgresql_using=f"{field}::numeric(24,12)",
        )
    op.add_column("cigar_grade_records", sa.Column("market_department", sa.String(255)))
    op.create_index(
        "ix_cigar_grade_records_market_department", "cigar_grade_records", ["market_department"]
    )
    op.add_column(
        "cigar_grade_records",
        sa.Column(
            "customer_base_match_status", sa.String(20), nullable=False, server_default="未匹配"
        ),
    )
    op.execute(
        """
        UPDATE cigar_grade_records AS records
        SET market_department = snapshots.market_department,
            customer_base_match_status = '已匹配'
        FROM customer_base_snapshots AS snapshots
        WHERE snapshots.batch_id = records.batch_id
          AND snapshots.customer_code = records.customer_code
        """
    )
    assignments = ",\n".join(
        f"{field} = NULLIF(staging.normalized_data ->> '{field}', '')::numeric(24,12)"
        for field in DECIMAL_FIELDS
    )
    op.execute(
        f"""
        UPDATE cigar_grade_records AS records
        SET {assignments}
        FROM import_staging_rows AS staging
        WHERE staging.batch_id = records.batch_id
          AND staging.source_type = 'CIGAR_SCORING'
          AND staging.source_row_number = records.source_row_number
        """
    )
    op.alter_column("cigar_grade_records", "customer_base_match_status", server_default=None)


def downgrade() -> None:
    op.drop_column("cigar_grade_records", "customer_base_match_status")
    op.drop_index("ix_cigar_grade_records_market_department", table_name="cigar_grade_records")
    op.drop_column("cigar_grade_records", "market_department")
    for field in DECIMAL_FIELDS:
        op.alter_column(
            "cigar_grade_records",
            field,
            type_=sa.Numeric(18, 6),
            existing_type=sa.Numeric(24, 12),
            postgresql_using=f"{field}::numeric(18,6)",
        )
