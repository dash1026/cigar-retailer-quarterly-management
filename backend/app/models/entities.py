from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin, utcnow


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=True)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    roles: Mapped[list["Role"]] = relationship(secondary="user_roles", back_populates="users")


class UserSession(UUIDMixin, Base):
    __tablename__ = "user_sessions"
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    csrf_token_hash: Mapped[str] = mapped_column(String(128))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    last_accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    ip_address: Mapped[str | None] = mapped_column(String(80))
    user_agent: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    user: Mapped[User] = relationship()


class Role(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "roles"
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    users: Mapped[list[User]] = relationship(secondary="user_roles", back_populates="roles")
    permissions: Mapped[list["Permission"]] = relationship(
        secondary="role_permissions", back_populates="roles"
    )


class Permission(UUIDMixin, Base):
    __tablename__ = "permissions"
    code: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    roles: Mapped[list[Role]] = relationship(
        secondary="role_permissions", back_populates="permissions"
    )


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    role_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("user_id", "role_id"),)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    )
    permission_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True
    )
    __table_args__ = (UniqueConstraint("role_id", "permission_id"),)


class ReportingPeriod(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "reporting_periods"
    year: Mapped[int] = mapped_column(Integer)
    quarter: Mapped[int] = mapped_column(Integer)
    period_code: Mapped[str] = mapped_column(String(10), unique=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="OPEN")
    __table_args__ = (
        UniqueConstraint("year", "quarter"),
        CheckConstraint("quarter in (1,2,3,4)", name="ck_reporting_period_quarter"),
    )


class ImportBatch(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "import_batches"
    batch_number: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    period_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("reporting_periods.id"))
    version_number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(40), default="UPLOADED", index=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    customer_file_original_name: Mapped[str] = mapped_column(String(255))
    customer_file_storage_path: Mapped[str] = mapped_column(String(500))
    customer_file_size: Mapped[int] = mapped_column(Integer)
    customer_file_sha256: Mapped[str] = mapped_column(String(64))
    scoring_file_original_name: Mapped[str] = mapped_column(String(255))
    scoring_file_storage_path: Mapped[str] = mapped_column(String(500))
    scoring_file_size: Mapped[int] = mapped_column(Integer)
    scoring_file_sha256: Mapped[str] = mapped_column(String(64))
    scoring_rule_version: Mapped[str] = mapped_column(String(30), default="1.0.0")
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    success_rows: Mapped[int] = mapped_column(Integer, default=0)
    warning_rows: Mapped[int] = mapped_column(Integer, default=0)
    failed_rows: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    confirmed_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    remark: Mapped[str | None] = mapped_column(Text)
    error_summary: Mapped[str | None] = mapped_column(Text)
    period: Mapped[ReportingPeriod] = relationship()
    __table_args__ = (
        UniqueConstraint("period_id", "version_number"),
        UniqueConstraint(
            "period_id",
            "customer_file_sha256",
            "scoring_file_sha256",
            name="uq_batch_period_file_sha",
        ),
        Index(
            "uq_import_batches_current_period",
            "period_id",
            unique=True,
            postgresql_where=(is_current.is_(True)),
        ),
    )


class Retailer(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "retailers"
    customer_code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    current_customer_name: Mapped[str | None] = mapped_column(String(255))
    current_credit_grade: Mapped[str | None] = mapped_column(String(20))
    current_department_name: Mapped[str | None] = mapped_column(String(255))
    current_marketing_route: Mapped[str | None] = mapped_column(String(255))
    first_seen_period_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("reporting_periods.id")
    )
    last_seen_period_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("reporting_periods.id")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class CustomerBaseSnapshot(UUIDMixin, Base):
    __tablename__ = "customer_base_snapshots"
    period_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("reporting_periods.id"), index=True
    )
    batch_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("import_batches.id"), index=True
    )
    retailer_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("retailers.id"), index=True
    )
    customer_code: Mapped[str] = mapped_column(String(80), index=True)
    customer_name: Mapped[str | None] = mapped_column(String(255))
    market_department: Mapped[str | None] = mapped_column(String(255))
    credit_grade: Mapped[str | None] = mapped_column(String(20))
    source_sheet_name: Mapped[str] = mapped_column(String(120))
    source_row_number: Mapped[int] = mapped_column(Integer)
    validation_status: Mapped[str] = mapped_column(String(20), default="SUCCESS")
    validation_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("batch_id", "customer_code"),)


class CigarGradeRecord(UUIDMixin, Base):
    __tablename__ = "cigar_grade_records"
    period_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("reporting_periods.id"), index=True
    )
    batch_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("import_batches.id"), index=True
    )
    retailer_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("retailers.id"), index=True
    )
    source_sheet_name: Mapped[str] = mapped_column(String(120))
    source_row_number: Mapped[int] = mapped_column(Integer)
    execution_date: Mapped[date | None] = mapped_column(Date)
    previous_grading_date: Mapped[date | None] = mapped_column(Date)
    customer_code: Mapped[str] = mapped_column(String(80), index=True)
    customer_name: Mapped[str | None] = mapped_column(String(255), index=True)
    base_customer_name: Mapped[str | None] = mapped_column(String(255))
    market_department: Mapped[str | None] = mapped_column(String(255), index=True)
    department_name: Mapped[str | None] = mapped_column(String(255), index=True)
    marketing_route: Mapped[str | None] = mapped_column(String(255), index=True)
    original_total_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    calculated_cigar_grade: Mapped[str | None] = mapped_column(String(50))
    current_cigarette_grade: Mapped[str | None] = mapped_column(String(50))
    current_cigar_grade: Mapped[str | None] = mapped_column(String(50), index=True)
    previous_cigar_grade: Mapped[str | None] = mapped_column(String(50))
    purchase_quantity: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    purchase_quantity_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    tasting_area: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    tasting_area_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    domestic_mid_high_purchase_amount: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    domestic_mid_high_amount_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    operating_specification_count: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    operating_specification_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    display_area: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    display_area_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    has_display_area: Mapped[str | None] = mapped_column(String(50))
    has_display_area_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    storage_facility: Mapped[str | None] = mapped_column(String(100))
    storage_facility_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    purchase_amount: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    purchase_amount_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    professional_ability: Mapped[str | None] = mapped_column(String(100))
    professional_ability_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    credit_grade_snapshot: Mapped[str | None] = mapped_column(String(20), index=True)
    integrity_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    four_indicator_score_total: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    business_weighted_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12))
    final_score: Mapped[Decimal | None] = mapped_column(Numeric(24, 12), index=True)
    terminal_type: Mapped[str | None] = mapped_column(String(20), index=True)
    customer_base_match_status: Mapped[str] = mapped_column(String(20), default="未匹配")
    validation_status: Mapped[str] = mapped_column(String(20), default="SUCCESS", index=True)
    validation_message: Mapped[str | None] = mapped_column(Text)
    scoring_rule_version: Mapped[str] = mapped_column(String(30))
    created_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        UniqueConstraint("batch_id", "source_row_number"),
        Index("ix_cigar_period_customer", "period_id", "customer_code"),
        Index("ix_cigar_period_terminal", "period_id", "terminal_type"),
        Index("ix_cigar_period_department", "period_id", "department_name"),
        Index("ix_cigar_retailer_period", "retailer_id", "period_id"),
        Index("ix_cigar_batch_validation", "batch_id", "validation_status"),
    )


class ImportStagingRow(UUIDMixin, Base):
    __tablename__ = "import_staging_rows"
    batch_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("import_batches.id"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(30), index=True)
    sheet_name: Mapped[str] = mapped_column(String(120))
    source_row_number: Mapped[int] = mapped_column(Integer)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    normalized_data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    validation_status: Mapped[str] = mapped_column(String(20), index=True)
    validation_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        UniqueConstraint(
            "batch_id", "source_type", "source_row_number", name="uq_staging_batch_source_row"
        ),
    )


class ScoringRuleVersion(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "scoring_rule_versions"
    version_code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    business_weight: Mapped[Decimal] = mapped_column(Numeric(8, 6))
    integrity_score_a: Mapped[Decimal] = mapped_column(Numeric(8, 6))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    created_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))


class AuditLog(UUIDMixin, Base):
    __tablename__ = "audit_logs"
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id"), index=True
    )
    action: Mapped[str] = mapped_column(String(80), index=True)
    resource_type: Mapped[str | None] = mapped_column(String(80))
    resource_id: Mapped[str | None] = mapped_column(String(80))
    request_id: Mapped[str | None] = mapped_column(String(80), index=True)
    ip_address: Mapped[str | None] = mapped_column(String(80))
    user_agent: Mapped[str | None] = mapped_column(String(500))
    result: Mapped[str] = mapped_column(String(30))
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )


class LoginLog(UUIDMixin, Base):
    __tablename__ = "login_logs"
    username: Mapped[str] = mapped_column(String(80), index=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id"), index=True
    )
    ip_address: Mapped[str | None] = mapped_column(String(80))
    user_agent: Mapped[str | None] = mapped_column(String(500))
    success: Mapped[bool] = mapped_column(Boolean)
    failure_reason: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
