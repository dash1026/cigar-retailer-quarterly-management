from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from typing import Any, cast
from uuid import uuid4

import structlog
from fastapi import UploadFile
from sqlalchemy import func, insert, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.domain.importer.customer_file_parser import parse_customer_file
from app.domain.importer.file_security import sanitize_filename, sha256_file, validate_xlsx
from app.domain.importer.matcher import match_and_calculate
from app.domain.importer.models import CalculatedRecord, CustomerBaseRow, ScoringRow
from app.domain.importer.scoring_file_parser import parse_scoring_file
from app.models.entities import (
    CigarGradeRecord,
    CustomerBaseSnapshot,
    ImportBatch,
    ImportStagingRow,
    Retailer,
    ReportingPeriod,
)
from app.services.period_service import get_or_create_period

settings = get_settings()
logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class PreparedImport:
    customer_rows: list[CustomerBaseRow]
    scoring_rows: list[ScoringRow]
    calculated: list[CalculatedRecord]


def _log_stage(stage: str, started_at: float, **detail: object) -> None:
    logger.info(
        "import_stage",
        stage=stage,
        duration_ms=round((perf_counter() - started_at) * 1000, 2),
        **detail,
    )


def _prepare_files(customer_path: Path, scoring_path: Path) -> PreparedImport:
    started_at = perf_counter()
    customer_rows = parse_customer_file(customer_path)
    _log_stage("parse_customer_file", started_at, rows=len(customer_rows))
    started_at = perf_counter()
    scoring_rows = parse_scoring_file(scoring_path)
    _log_stage("parse_scoring_file", started_at, rows=len(scoring_rows))
    started_at = perf_counter()
    calculated = match_and_calculate(customer_rows, scoring_rows)
    _log_stage("match_and_calculate", started_at, rows=len(calculated))
    return PreparedImport(customer_rows, scoring_rows, calculated)


def _jsonable(value: Any) -> Any:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "as_tuple"):
        return str(value)
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return value


def _optional_date(value: object) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _optional_decimal(value: object) -> Decimal | None:
    if value in (None, ""):
        return None
    return Decimal(str(value))


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _json_dict(value: object) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def _scoring_from_json(data: dict[str, object]) -> ScoringRow:
    return ScoringRow(
        sheet_name=str(data["sheet_name"]),
        row_number=int(str(data["row_number"])),
        execution_date=_optional_date(data.get("execution_date")),
        previous_grading_date=_optional_date(data.get("previous_grading_date")),
        customer_code=str(data["customer_code"]),
        customer_name=_optional_str(data.get("customer_name")),
        department_name=_optional_str(data.get("department_name")),
        marketing_route=_optional_str(data.get("marketing_route")),
        original_total_score=_optional_decimal(data.get("original_total_score")),
        calculated_cigar_grade=_optional_str(data.get("calculated_cigar_grade")),
        current_cigarette_grade=_optional_str(data.get("current_cigarette_grade")),
        current_cigar_grade=_optional_str(data.get("current_cigar_grade")),
        previous_cigar_grade=_optional_str(data.get("previous_cigar_grade")),
        purchase_quantity=_optional_decimal(data.get("purchase_quantity")),
        purchase_quantity_score=_optional_decimal(data.get("purchase_quantity_score")),
        tasting_area=_optional_decimal(data.get("tasting_area")),
        tasting_area_score=_optional_decimal(data.get("tasting_area_score")),
        domestic_mid_high_purchase_amount=_optional_decimal(
            data.get("domestic_mid_high_purchase_amount")
        ),
        domestic_mid_high_amount_score=_optional_decimal(
            data.get("domestic_mid_high_amount_score")
        ),
        operating_specification_count=_optional_decimal(data.get("operating_specification_count")),
        operating_specification_score=_optional_decimal(data.get("operating_specification_score")),
        display_area=_optional_decimal(data.get("display_area")),
        display_area_score=_optional_decimal(data.get("display_area_score")),
        has_display_area=_optional_str(data.get("has_display_area")),
        has_display_area_score=_optional_decimal(data.get("has_display_area_score")),
        storage_facility=_optional_str(data.get("storage_facility")),
        storage_facility_score=_optional_decimal(data.get("storage_facility_score")),
        purchase_amount=_optional_decimal(data.get("purchase_amount")),
        purchase_amount_score=_optional_decimal(data.get("purchase_amount_score")),
        professional_ability=_optional_str(data.get("professional_ability")),
        professional_ability_score=_optional_decimal(data.get("professional_ability_score")),
        raw_data=_json_dict(data.get("raw_data")),
    )


def _load_prepared_from_staging(db: Session, batch_id: str) -> PreparedImport:
    started_at = perf_counter()
    staging_rows = db.scalars(
        select(ImportStagingRow)
        .where(ImportStagingRow.batch_id == batch_id)
        .order_by(ImportStagingRow.source_type, ImportStagingRow.source_row_number)
    ).all()
    customer_rows: list[CustomerBaseRow] = []
    scoring_rows: list[ScoringRow] = []
    calculated: list[CalculatedRecord] = []
    for row in staging_rows:
        data = row.normalized_data
        if row.source_type == "CUSTOMER_BASE":
            customer_rows.append(
                CustomerBaseRow(
                    sheet_name=str(data["sheet_name"]),
                    row_number=int(str(data["row_number"])),
                    customer_code=str(data["customer_code"]),
                    customer_name=_optional_str(data.get("customer_name")),
                    credit_grade=_optional_str(data.get("credit_grade")),
                    market_department=_optional_str(data.get("market_department")),
                )
            )
            continue
        if row.source_type != "CIGAR_SCORING":
            continue
        scoring = _scoring_from_json(data)
        scoring_rows.append(scoring)
        calculated.append(
            CalculatedRecord(
                scoring=scoring,
                base_customer_name=_optional_str(data.get("base_customer_name")),
                credit_grade=_optional_str(data.get("credit_grade")),
                integrity_score=Decimal(str(data["integrity_score"])),
                four_indicator_score_total=_optional_decimal(
                    data.get("four_indicator_score_total")
                ),
                business_weighted_score=_optional_decimal(data.get("business_weighted_score")),
                final_score=_optional_decimal(data.get("final_score")),
                terminal_type=_optional_str(data.get("terminal_type")),
                validation_status=row.validation_status,
                validation_message=row.validation_message or "",
            )
        )
    if not customer_rows or not scoring_rows:
        raise AppError(ErrorCode.VALIDATION_FAILED, "批次暂存数据不完整，无法确认")
    _log_stage(
        "load_staging",
        started_at,
        customer_rows=len(customer_rows),
        scoring_rows=len(scoring_rows),
    )
    return PreparedImport(customer_rows, scoring_rows, calculated)


def _save_upload(file: UploadFile, root: Path) -> tuple[Path, int, str]:
    original = sanitize_filename(file.filename or "upload.xlsx")
    if not original.lower().endswith(".xlsx") or original.lower().endswith(".xlsm"):
        raise AppError(ErrorCode.EXCEL_FORMAT_ERROR, "仅允许 .xlsx 文件")
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{uuid4()}_{original}"
    size = 0
    with path.open("wb") as out:
        while chunk := file.file.read(1024 * 1024):
            size += len(chunk)
            if size > settings.max_upload_size_mb * 1024 * 1024:
                path.unlink(missing_ok=True)
                raise AppError(ErrorCode.FILE_TOO_LARGE, "文件超过大小限制")
            out.write(chunk)
    validate_xlsx(path, settings.max_upload_size_mb * 1024 * 1024)
    return path, size, sha256_file(path)


def _create_batch(
    db: Session,
    year: int,
    quarter: int,
    customer_file: UploadFile,
    scoring_file: UploadFile,
    remark: str | None,
    user_id: str,
) -> tuple[ImportBatch, PreparedImport | None]:
    period = get_or_create_period(db, year, quarter)
    db.execute(select(ReportingPeriod).where(ReportingPeriod.id == period.id).with_for_update())
    if period.status != "OPEN":
        raise AppError(ErrorCode.PERIOD_CLOSED, "季度已关闭")
    customer_path, customer_size, customer_sha = _save_upload(customer_file, settings.upload_root)
    scoring_path, scoring_size, scoring_sha = _save_upload(scoring_file, settings.upload_root)
    existing = db.scalar(
        select(ImportBatch).where(
            ImportBatch.period_id == period.id,
            ImportBatch.customer_file_sha256 == customer_sha,
            ImportBatch.scoring_file_sha256 == scoring_sha,
        )
    )
    if existing:
        customer_path.unlink(missing_ok=True)
        scoring_path.unlink(missing_ok=True)
        return existing, None
    try:
        prepared = _prepare_files(customer_path, scoring_path)
    except Exception:
        customer_path.unlink(missing_ok=True)
        scoring_path.unlink(missing_ok=True)
        raise
    customer_rows = prepared.customer_rows
    scoring_rows = prepared.scoring_rows
    if (
        len(customer_rows) < len(scoring_rows)
        and any(r.credit_grade for r in customer_rows) is False
    ):
        raise AppError(ErrorCode.FILE_TYPE_ORDER_ERROR, "两份文件类型或顺序错误")
    sequence = (
        db.scalar(
            select(func.max(ImportBatch.version_number)).where(ImportBatch.period_id == period.id)
        )
        or 0
    ) + 1
    batch = ImportBatch(
        batch_number=f"{period.period_code}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        period_id=period.id,
        version_number=sequence,
        status="READY_TO_CONFIRM",
        customer_file_original_name=customer_file.filename or "customer.xlsx",
        customer_file_storage_path=str(customer_path),
        customer_file_size=customer_size,
        customer_file_sha256=customer_sha,
        scoring_file_original_name=scoring_file.filename or "scoring.xlsx",
        scoring_file_storage_path=str(scoring_path),
        scoring_file_size=scoring_size,
        scoring_file_sha256=scoring_sha,
        scoring_rule_version=settings.scoring_rule_version,
        uploaded_by=user_id,
        remark=remark,
    )
    calculated = prepared.calculated
    batch.total_rows = len(calculated)
    batch.success_rows = sum(1 for x in calculated if x.validation_status == "SUCCESS")
    batch.warning_rows = sum(1 for x in calculated if x.validation_status == "WARNING")
    batch.failed_rows = sum(1 for x in calculated if x.validation_status == "FAILED")
    db.add(batch)
    db.flush()
    staging_started_at = perf_counter()
    staging_mappings: list[dict[str, object]] = []
    created_at = datetime.now(timezone.utc)
    customer_by_code = {row.customer_code: row for row in customer_rows}
    for row in customer_rows:
        staging_mappings.append(
            {
                "id": str(uuid4()),
                "batch_id": batch.id,
                "source_type": "CUSTOMER_BASE",
                "sheet_name": row.sheet_name,
                "source_row_number": row.row_number,
                "raw_data": {
                    "许可证号": row.customer_code,
                    "客户名称": row.customer_name,
                    "市场部": row.market_department,
                    "信用等级": row.credit_grade,
                },
                "normalized_data": _jsonable(row.__dict__),
                "validation_status": "SUCCESS",
                "validation_message": "",
                "created_at": created_at,
            }
        )
    for record in calculated:
        s = record.scoring
        base_customer = customer_by_code.get(s.customer_code)
        norm = {
            "customer_code": s.customer_code,
            "customer_name": s.customer_name,
            "base_customer_name": record.base_customer_name,
            "credit_grade": record.credit_grade,
            "market_department": base_customer.market_department if base_customer else None,
            "customer_base_match_status": "已匹配" if base_customer else "未匹配",
            "integrity_score": str(record.integrity_score),
            "four_indicator_score_total": str(record.four_indicator_score_total)
            if record.four_indicator_score_total is not None
            else None,
            "business_weighted_score": str(record.business_weighted_score)
            if record.business_weighted_score is not None
            else None,
            "final_score": str(record.final_score) if record.final_score is not None else None,
            "terminal_type": record.terminal_type,
        }
        staging_mappings.append(
            {
                "id": str(uuid4()),
                "batch_id": batch.id,
                "source_type": "CIGAR_SCORING",
                "sheet_name": s.sheet_name,
                "source_row_number": s.row_number,
                "raw_data": _jsonable(s.raw_data),
                "normalized_data": _jsonable(norm | s.__dict__),
                "validation_status": record.validation_status,
                "validation_message": record.validation_message,
                "created_at": created_at,
            }
        )
    db.execute(insert(ImportStagingRow), staging_mappings)
    db.commit()
    _log_stage("write_staging", staging_started_at, rows=len(staging_mappings))
    db.refresh(batch)
    return batch, prepared


def create_batch(
    db: Session,
    year: int,
    quarter: int,
    customer_file: UploadFile,
    scoring_file: UploadFile,
    remark: str | None,
    user_id: str,
) -> ImportBatch:
    batch, _ = _create_batch(db, year, quarter, customer_file, scoring_file, remark, user_id)
    return batch


def create_and_activate_batch(
    db: Session,
    year: int,
    quarter: int,
    customer_file: UploadFile,
    scoring_file: UploadFile,
    remark: str | None,
    user_id: str,
) -> ImportBatch:
    batch, prepared = _create_batch(db, year, quarter, customer_file, scoring_file, remark, user_id)
    batch = confirm_batch(db, batch, user_id, prepared=prepared)
    return publish_batch(db, batch, user_id)


def confirm_batch(
    db: Session,
    batch: ImportBatch,
    user_id: str,
    *,
    prepared: PreparedImport | None = None,
) -> ImportBatch:
    if batch.status in {"COMPLETED", "COMPLETED_WITH_WARNINGS", "PUBLISHED"}:
        return batch
    if batch.status != "READY_TO_CONFIRM":
        raise AppError(ErrorCode.VALIDATION_FAILED, "批次当前状态不能确认")
    existing = (
        db.scalar(
            select(func.count())
            .select_from(CigarGradeRecord)
            .where(CigarGradeRecord.batch_id == batch.id)
        )
        or 0
    )
    if existing:
        return batch
    prepared = prepared or _load_prepared_from_staging(db, batch.id)
    customer_rows = prepared.customer_rows
    scoring_rows = prepared.scoring_rows
    calculated = prepared.calculated
    import_started_at = perf_counter()
    batch.status = "IMPORTING"
    batch.processing_started_at = datetime.now(timezone.utc)
    customer_by_code = {r.customer_code: r for r in customer_rows}
    all_codes = set(customer_by_code) | {row.customer_code for row in scoring_rows}
    retailer_by_code = {
        retailer.customer_code: retailer
        for retailer in db.scalars(
            select(Retailer).where(Retailer.customer_code.in_(all_codes))
        ).all()
    }
    new_retailers: list[Retailer] = []
    for code in set(customer_by_code) | {r.scoring.customer_code for r in calculated}:
        retailer = retailer_by_code.get(code)
        if not retailer:
            base = customer_by_code.get(code)
            retailer = Retailer(
                id=str(uuid4()),
                customer_code=code,
                current_customer_name=base.customer_name if base else None,
                current_credit_grade=base.credit_grade if base else None,
                current_department_name=base.market_department if base else None,
                first_seen_period_id=batch.period_id,
                last_seen_period_id=batch.period_id,
            )
            new_retailers.append(retailer)
            retailer_by_code[code] = retailer
    db.add_all(new_retailers)
    # IDs are assigned in Python, but one flush is still required to materialize parent rows
    # before SQLAlchemy writes snapshots and grade records that reference them.
    db.flush()
    snapshots: list[CustomerBaseSnapshot] = []
    for base in customer_rows:
        retailer = retailer_by_code[base.customer_code]
        snapshots.append(
            CustomerBaseSnapshot(
                period_id=batch.period_id,
                batch_id=batch.id,
                retailer_id=retailer.id,
                customer_code=base.customer_code,
                customer_name=base.customer_name,
                market_department=base.market_department,
                credit_grade=base.credit_grade,
                source_sheet_name=base.sheet_name,
                source_row_number=base.row_number,
                validation_status="SUCCESS",
            )
        )
    db.add_all(snapshots)
    grade_records: list[CigarGradeRecord] = []
    for rec in calculated:
        s = rec.scoring
        base_customer = customer_by_code.get(s.customer_code)
        retailer = retailer_by_code[s.customer_code]
        retailer.current_customer_name = s.customer_name or rec.base_customer_name
        retailer.current_credit_grade = rec.credit_grade
        retailer.current_department_name = s.department_name
        retailer.current_marketing_route = s.marketing_route
        retailer.last_seen_period_id = batch.period_id
        grade_records.append(
            CigarGradeRecord(
                period_id=batch.period_id,
                batch_id=batch.id,
                retailer_id=retailer.id,
                source_sheet_name=s.sheet_name,
                source_row_number=s.row_number,
                execution_date=s.execution_date,
                previous_grading_date=s.previous_grading_date,
                customer_code=s.customer_code,
                customer_name=s.customer_name,
                base_customer_name=rec.base_customer_name,
                market_department=base_customer.market_department if base_customer else None,
                department_name=s.department_name,
                marketing_route=s.marketing_route,
                original_total_score=s.original_total_score,
                calculated_cigar_grade=s.calculated_cigar_grade,
                current_cigarette_grade=s.current_cigarette_grade,
                current_cigar_grade=s.current_cigar_grade,
                previous_cigar_grade=s.previous_cigar_grade,
                purchase_quantity=s.purchase_quantity,
                purchase_quantity_score=s.purchase_quantity_score,
                tasting_area=s.tasting_area,
                tasting_area_score=s.tasting_area_score,
                domestic_mid_high_purchase_amount=s.domestic_mid_high_purchase_amount,
                domestic_mid_high_amount_score=s.domestic_mid_high_amount_score,
                operating_specification_count=s.operating_specification_count,
                operating_specification_score=s.operating_specification_score,
                display_area=s.display_area,
                display_area_score=s.display_area_score,
                has_display_area=s.has_display_area,
                has_display_area_score=s.has_display_area_score,
                storage_facility=s.storage_facility,
                storage_facility_score=s.storage_facility_score,
                purchase_amount=s.purchase_amount,
                purchase_amount_score=s.purchase_amount_score,
                professional_ability=s.professional_ability,
                professional_ability_score=s.professional_ability_score,
                credit_grade_snapshot=rec.credit_grade,
                integrity_score=rec.integrity_score,
                four_indicator_score_total=rec.four_indicator_score_total,
                business_weighted_score=rec.business_weighted_score,
                final_score=rec.final_score,
                terminal_type=rec.terminal_type,
                customer_base_match_status="已匹配" if base_customer else "未匹配",
                validation_status=rec.validation_status,
                validation_message=rec.validation_message,
                scoring_rule_version=batch.scoring_rule_version,
                created_by=user_id,
            )
        )
    db.add_all(grade_records)
    batch.success_rows = sum(1 for x in calculated if x.validation_status == "SUCCESS")
    batch.warning_rows = sum(1 for x in calculated if x.validation_status == "WARNING")
    batch.failed_rows = sum(1 for x in calculated if x.validation_status == "FAILED")
    batch.status = "COMPLETED_WITH_WARNINGS" if batch.warning_rows else "COMPLETED"
    batch.confirmed_by = user_id
    batch.confirmed_at = datetime.now(timezone.utc)
    batch.processing_completed_at = datetime.now(timezone.utc)
    db.commit()
    _log_stage(
        "write_confirmed_records",
        import_started_at,
        new_retailers=len(new_retailers),
        snapshots=len(snapshots),
        grade_records=len(grade_records),
    )
    db.refresh(batch)
    return batch


def publish_batch(db: Session, batch: ImportBatch, user_id: str) -> ImportBatch:
    if batch.status not in {"COMPLETED", "COMPLETED_WITH_WARNINGS", "PUBLISHED"}:
        raise AppError(ErrorCode.BATCH_CANNOT_PUBLISH, "批次不能发布")
    db.execute(
        select(ReportingPeriod).where(ReportingPeriod.id == batch.period_id).with_for_update()
    )
    db.execute(
        update(ImportBatch).where(ImportBatch.period_id == batch.period_id).values(is_current=False)
    )
    batch.is_current = True
    batch.is_published = True
    batch.status = "PUBLISHED"
    batch.published_by = user_id
    batch.published_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(batch)
    return batch


def activate_uploaded_batch(db: Session, batch: ImportBatch, user_id: str) -> ImportBatch:
    """Make a newly uploaded quarter import immediately become the query source."""
    batch = confirm_batch(db, batch, user_id)
    return publish_batch(db, batch, user_id)
