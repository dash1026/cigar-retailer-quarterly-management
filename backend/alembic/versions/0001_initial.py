"""initial schema and seed data

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-08
"""

from collections.abc import Sequence
from decimal import Decimal
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _id() -> str:
    return str(uuid4())


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("username", sa.String(80), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True)),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        sa.Column("password_changed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("username"),
    )
    op.create_index("ix_users_username", "users", ["username"])
    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "permissions",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "user_roles",
        sa.Column("user_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "role_id"),
    )
    op.create_table(
        "role_permissions",
        sa.Column("role_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("permission_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
        sa.UniqueConstraint("role_id", "permission_id"),
    )
    op.create_table(
        "reporting_periods",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("quarter", sa.Integer(), nullable=False),
        sa.Column("period_code", sa.String(10), nullable=False, unique=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="OPEN"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("quarter in (1,2,3,4)", name="ck_reporting_period_quarter"),
        sa.UniqueConstraint("year", "quarter"),
    )
    op.create_table(
        "import_batches",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("batch_number", sa.String(60), nullable=False, unique=True),
        sa.Column("period_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("reporting_periods.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="UPLOADED"),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("customer_file_original_name", sa.String(255), nullable=False),
        sa.Column("customer_file_storage_path", sa.String(500), nullable=False),
        sa.Column("customer_file_size", sa.Integer(), nullable=False),
        sa.Column("customer_file_sha256", sa.String(64), nullable=False),
        sa.Column("scoring_file_original_name", sa.String(255), nullable=False),
        sa.Column("scoring_file_storage_path", sa.String(500), nullable=False),
        sa.Column("scoring_file_size", sa.Integer(), nullable=False),
        sa.Column("scoring_file_sha256", sa.String(64), nullable=False),
        sa.Column("scoring_rule_version", sa.String(30), nullable=False, server_default="1.0.0"),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("success_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("warning_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("confirmed_by", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
        sa.Column("published_by", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("processing_started_at", sa.DateTime(timezone=True)),
        sa.Column("processing_completed_at", sa.DateTime(timezone=True)),
        sa.Column("remark", sa.Text()),
        sa.Column("error_summary", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("period_id", "version_number"),
    )
    op.create_index("ix_import_batches_batch_number", "import_batches", ["batch_number"])
    op.create_index("ix_import_batches_status", "import_batches", ["status"])
    op.create_index("uq_import_batches_current_period", "import_batches", ["period_id"], unique=True, postgresql_where=sa.text("is_current IS TRUE"))
    op.create_table(
        "retailers",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("customer_code", sa.String(80), nullable=False, unique=True),
        sa.Column("current_customer_name", sa.String(255)),
        sa.Column("current_credit_grade", sa.String(20)),
        sa.Column("current_department_name", sa.String(255)),
        sa.Column("current_marketing_route", sa.String(255)),
        sa.Column("first_seen_period_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("reporting_periods.id")),
        sa.Column("last_seen_period_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("reporting_periods.id")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_retailers_customer_code", "retailers", ["customer_code"])
    op.create_table(
        "customer_base_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("period_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("reporting_periods.id"), nullable=False),
        sa.Column("batch_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("import_batches.id"), nullable=False),
        sa.Column("retailer_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("retailers.id")),
        sa.Column("customer_code", sa.String(80), nullable=False),
        sa.Column("customer_name", sa.String(255)),
        sa.Column("credit_grade", sa.String(20)),
        sa.Column("source_sheet_name", sa.String(120), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("validation_status", sa.String(20), nullable=False, server_default="SUCCESS"),
        sa.Column("validation_message", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("batch_id", "customer_code"),
    )
    for col in ["period_id", "batch_id", "retailer_id", "customer_code"]:
        op.create_index(f"ix_customer_base_snapshots_{col}", "customer_base_snapshots", [col])
    op.create_table(
        "cigar_grade_records",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("period_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("reporting_periods.id"), nullable=False),
        sa.Column("batch_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("import_batches.id"), nullable=False),
        sa.Column("retailer_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("retailers.id")),
        sa.Column("source_sheet_name", sa.String(120), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("execution_date", sa.Date()),
        sa.Column("previous_grading_date", sa.Date()),
        sa.Column("customer_code", sa.String(80), nullable=False),
        sa.Column("customer_name", sa.String(255)),
        sa.Column("base_customer_name", sa.String(255)),
        sa.Column("department_name", sa.String(255)),
        sa.Column("marketing_route", sa.String(255)),
        sa.Column("original_total_score", sa.Numeric(18, 6)),
        sa.Column("calculated_cigar_grade", sa.String(50)),
        sa.Column("current_cigarette_grade", sa.String(50)),
        sa.Column("current_cigar_grade", sa.String(50)),
        sa.Column("previous_cigar_grade", sa.String(50)),
        sa.Column("purchase_quantity", sa.Numeric(18, 6)),
        sa.Column("purchase_quantity_score", sa.Numeric(18, 6)),
        sa.Column("tasting_area", sa.Numeric(18, 6)),
        sa.Column("tasting_area_score", sa.Numeric(18, 6)),
        sa.Column("domestic_mid_high_purchase_amount", sa.Numeric(18, 6)),
        sa.Column("domestic_mid_high_amount_score", sa.Numeric(18, 6)),
        sa.Column("operating_specification_count", sa.Numeric(18, 6)),
        sa.Column("operating_specification_score", sa.Numeric(18, 6)),
        sa.Column("display_area", sa.Numeric(18, 6)),
        sa.Column("display_area_score", sa.Numeric(18, 6)),
        sa.Column("has_display_area", sa.String(50)),
        sa.Column("has_display_area_score", sa.Numeric(18, 6)),
        sa.Column("storage_facility", sa.String(100)),
        sa.Column("storage_facility_score", sa.Numeric(18, 6)),
        sa.Column("purchase_amount", sa.Numeric(18, 6)),
        sa.Column("purchase_amount_score", sa.Numeric(18, 6)),
        sa.Column("professional_ability", sa.String(100)),
        sa.Column("professional_ability_score", sa.Numeric(18, 6)),
        sa.Column("credit_grade_snapshot", sa.String(20)),
        sa.Column("integrity_score", sa.Numeric(18, 6)),
        sa.Column("four_indicator_score_total", sa.Numeric(18, 6)),
        sa.Column("business_weighted_score", sa.Numeric(18, 6)),
        sa.Column("final_score", sa.Numeric(18, 6)),
        sa.Column("terminal_type", sa.String(20)),
        sa.Column("validation_status", sa.String(20), nullable=False, server_default="SUCCESS"),
        sa.Column("validation_message", sa.Text()),
        sa.Column("scoring_rule_version", sa.String(30), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("batch_id", "source_row_number"),
    )
    for col in ["period_id", "batch_id", "retailer_id", "customer_code", "customer_name", "department_name", "marketing_route", "credit_grade_snapshot", "terminal_type", "current_cigar_grade", "validation_status", "final_score"]:
        op.create_index(f"ix_cigar_grade_records_{col}", "cigar_grade_records", [col])
    op.create_index("ix_cigar_period_customer", "cigar_grade_records", ["period_id", "customer_code"])
    op.create_index("ix_cigar_period_terminal", "cigar_grade_records", ["period_id", "terminal_type"])
    op.create_index("ix_cigar_period_department", "cigar_grade_records", ["period_id", "department_name"])
    op.create_index("ix_cigar_retailer_period", "cigar_grade_records", ["retailer_id", "period_id"])
    op.create_index("ix_cigar_batch_validation", "cigar_grade_records", ["batch_id", "validation_status"])
    op.create_table(
        "import_staging_rows",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("batch_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("import_batches.id"), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("sheet_name", sa.String(120), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("raw_data", postgresql.JSONB(), nullable=False),
        sa.Column("normalized_data", postgresql.JSONB(), nullable=False),
        sa.Column("validation_status", sa.String(20), nullable=False),
        sa.Column("validation_message", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    for col in ["batch_id", "source_type", "validation_status"]:
        op.create_index(f"ix_import_staging_rows_{col}", "import_staging_rows", [col])
    op.create_table(
        "scoring_rule_versions",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("version_code", sa.String(30), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("business_weight", sa.Numeric(8, 6), nullable=False),
        sa.Column("integrity_score_a", sa.Numeric(8, 6), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("effective_from", sa.Date()),
        sa.Column("effective_to", sa.Date()),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("resource_type", sa.String(80)),
        sa.Column("resource_id", sa.String(80)),
        sa.Column("request_id", sa.String(80)),
        sa.Column("ip_address", sa.String(80)),
        sa.Column("user_agent", sa.String(500)),
        sa.Column("result", sa.String(30), nullable=False),
        sa.Column("detail", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    for col in ["user_id", "action", "request_id", "created_at"]:
        op.create_index(f"ix_audit_logs_{col}", "audit_logs", [col])
    op.create_table(
        "login_logs",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("username", sa.String(80), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id")),
        sa.Column("ip_address", sa.String(80)),
        sa.Column("user_agent", sa.String(500)),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("failure_reason", sa.String(200)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    for col in ["username", "user_id", "created_at"]:
        op.create_index(f"ix_login_logs_{col}", "login_logs", [col])

    roles = {"ADMIN": _id(), "OPERATOR": _id(), "AUDITOR": _id()}
    op.bulk_insert(sa.table("roles", sa.column("id"), sa.column("code"), sa.column("name"), sa.column("description")), [
        {"id": roles["ADMIN"], "code": "ADMIN", "name": "管理员", "description": "系统管理与发布权限"},
        {"id": roles["OPERATOR"], "code": "OPERATOR", "name": "操作员", "description": "上传、查询、对比与导出"},
        {"id": roles["AUDITOR"], "code": "AUDITOR", "name": "审计员", "description": "只读、导出与审计查看"},
    ])
    perm_codes = [
        "user:manage", "role:manage", "period:manage", "batch:upload", "batch:confirm",
        "batch:publish", "batch:archive", "record:read", "retailer:read", "comparison:read",
        "export:data", "audit:read", "config:manage",
    ]
    perms = {code: _id() for code in perm_codes}
    op.bulk_insert(sa.table("permissions", sa.column("id"), sa.column("code"), sa.column("name"), sa.column("description")), [
        {"id": pid, "code": code, "name": code, "description": code} for code, pid in perms.items()
    ])
    rp_rows = []
    admin_perms = perm_codes
    operator_perms = ["batch:upload", "batch:confirm", "record:read", "retailer:read", "comparison:read", "export:data"]
    auditor_perms = ["record:read", "retailer:read", "comparison:read", "export:data", "audit:read"]
    for role, allowed in [("ADMIN", admin_perms), ("OPERATOR", operator_perms), ("AUDITOR", auditor_perms)]:
        rp_rows += [{"role_id": roles[role], "permission_id": perms[p]} for p in allowed]
    op.bulk_insert(sa.table("role_permissions", sa.column("role_id"), sa.column("permission_id")), rp_rows)
    op.bulk_insert(sa.table("scoring_rule_versions", sa.column("id"), sa.column("version_code"), sa.column("name"), sa.column("description"), sa.column("business_weight"), sa.column("integrity_score_a"), sa.column("is_active")), [
        {"id": _id(), "version_code": "1.0.0", "name": "初始评分规则", "description": "四项指标合计乘以60%，A/AA/AAA诚信得10分", "business_weight": Decimal("0.60"), "integrity_score_a": Decimal("10"), "is_active": True}
    ])


def downgrade() -> None:
    for table in [
        "login_logs", "audit_logs", "scoring_rule_versions", "import_staging_rows",
        "cigar_grade_records", "customer_base_snapshots", "retailers", "import_batches",
        "reporting_periods", "role_permissions", "user_roles", "permissions", "roles", "users",
    ]:
        op.drop_table(table)
