from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import and_, func, select, true
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.errors import AppError, ErrorCode
from app.core.response import ok, page
from app.db.session import get_db
from app.domain.importer.excel_exporter import export_rows_to_xlsx_mapped
from app.models.entities import CigarGradeRecord, ImportBatch, ReportingPeriod
from app.services.audit_service import write_audit

router = APIRouter(prefix="/cigar-records", tags=["cigar-records"])

RESULT_COLUMNS = [
    ("执行日期", "execution_date"),
    ("上次测档日期", "previous_grading_date"),
    ("客户编码", "customer_code"),
    ("客户名称", "customer_name"),
    ("市场部", "market_department"),
    ("所属部门", "department_name"),
    ("所属营销线路", "marketing_route"),
    ("总得分", "original_total_score"),
    ("雪茄测算档位", "calculated_cigar_grade"),
    ("当前卷烟档位", "current_cigarette_grade"),
    ("雪茄当前档位", "current_cigar_grade"),
    ("雪茄上次档位", "previous_cigar_grade"),
    ("购进量", "purchase_quantity"),
    ("指标得分", "purchase_quantity_score"),
    ("品鉴区面积", "tasting_area"),
    ("指标得分", "tasting_area_score"),
    ("国产中高端雪茄烟购进金额", "domestic_mid_high_purchase_amount"),
    ("指标得分", "domestic_mid_high_amount_score"),
    ("经营规格数", "operating_specification_count"),
    ("指标得分", "operating_specification_score"),
    ("陈列区面积", "display_area"),
    ("指标得分", "display_area_score"),
    ("是否具有展示区", "has_display_area"),
    ("指标得分", "has_display_area_score"),
    ("储养设施", "storage_facility"),
    ("指标得分", "storage_facility_score"),
    ("购进金额", "purchase_amount"),
    ("指标得分", "purchase_amount_score"),
    ("专业经营能力", "professional_ability"),
    ("指标得分", "professional_ability_score"),
    ("客户信用等级", "credit_grade_snapshot"),
    ("诚信等级得分", "integrity_score"),
    ("四项指标合计", "four_indicator_score_total"),
    ("经营能力得分(60%)", "business_weighted_score"),
    ("最终得分", "final_score"),
    ("客户基础信息匹配状态", "customer_base_match_status"),
    ("终端类型", "terminal_type"),
    ("年份", "year"),
    ("季度", "quarter"),
]


def format_decimal(value: Decimal | None) -> str | None:
    if value is None:
        return None
    formatted = format(value, "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted or "0"


def format_final_score(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format(value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), ".3f")


def rec_out(r: CigarGradeRecord, year: int | None = None, quarter: int | None = None) -> dict:
    output = {}
    for c in r.__table__.columns:
        value = getattr(r, c.name)
        if isinstance(value, Decimal):
            output[c.name] = (
                format_final_score(value) if c.name == "final_score" else format_decimal(value)
            )
        else:
            output[c.name] = value
    output["year"] = year
    output["quarter"] = quarter
    return output


def rec_export_out(
    record: CigarGradeRecord, year: int | None = None, quarter: int | None = None
) -> dict:
    output = {column.name: getattr(record, column.name) for column in record.__table__.columns}
    output["year"] = year
    output["quarter"] = quarter
    if record.final_score is not None:
        output["final_score"] = record.final_score.quantize(
            Decimal("0.001"), rounding=ROUND_HALF_UP
        )
    return output


def _result_query(where):
    return (
        select(CigarGradeRecord, ReportingPeriod.year, ReportingPeriod.quarter)
        .join(ReportingPeriod, CigarGradeRecord.period_id == ReportingPeriod.id)
        .where(where)
    )


def _current_batch_subq(db: Session, year: int | None, quarter: int | None):
    stmt = (
        select(ImportBatch.id)
        .join(ReportingPeriod, ImportBatch.period_id == ReportingPeriod.id)
        .where(ImportBatch.is_current.is_(True))
    )
    if year:
        stmt = stmt.where(ReportingPeriod.year == year)
    if quarter:
        stmt = stmt.where(ReportingPeriod.quarter == quarter)
    return stmt


def _record_filters(
    db: Session,
    year: int | None = None,
    quarter: int | None = None,
    batch_id: str | None = None,
    customer_code: str | None = None,
    customer_name: str | None = None,
    market_department: str | None = None,
    terminal_type: str | None = None,
    department_name: str | None = None,
    marketing_route: str | None = None,
    validation_status: str | None = None,
) -> list:
    filters = []
    if batch_id:
        filters.append(CigarGradeRecord.batch_id == batch_id)
    elif year or quarter:
        filters.append(CigarGradeRecord.batch_id.in_(_current_batch_subq(db, year, quarter)))
    if customer_code:
        filters.append(CigarGradeRecord.customer_code.ilike(f"%{customer_code}%"))
    if customer_name:
        filters.append(CigarGradeRecord.customer_name.ilike(f"%{customer_name}%"))
    if market_department:
        filters.append(CigarGradeRecord.market_department.ilike(f"%{market_department}%"))
    if terminal_type:
        filters.append(CigarGradeRecord.terminal_type == terminal_type)
    if department_name:
        filters.append(CigarGradeRecord.department_name == department_name)
    if marketing_route:
        filters.append(CigarGradeRecord.marketing_route == marketing_route)
    if validation_status:
        filters.append(CigarGradeRecord.validation_status == validation_status)
    return filters


def _record_where(
    db: Session,
    year: int | None = None,
    quarter: int | None = None,
    batch_id: str | None = None,
    customer_code: str | None = None,
    customer_name: str | None = None,
    market_department: str | None = None,
    terminal_type: str | None = None,
    department_name: str | None = None,
    marketing_route: str | None = None,
    validation_status: str | None = None,
):
    filters = _record_filters(
        db,
        year,
        quarter,
        batch_id,
        customer_code,
        customer_name,
        market_department,
        terminal_type,
        department_name,
        marketing_route,
        validation_status,
    )
    return and_(*filters) if filters else true()


@router.get("")
def list_records(
    year: int | None = None,
    quarter: int | None = None,
    batch_id: str | None = None,
    customer_code: str | None = None,
    customer_name: str | None = None,
    market_department: str | None = None,
    terminal_type: str | None = None,
    department_name: str | None = None,
    marketing_route: str | None = None,
    validation_status: str | None = None,
    page_num: int = 1,
    pageSize: int = 200,
    db: Session = Depends(get_db),
    _=Depends(require_permission("record:read")),
):
    where = _record_where(
        db,
        year,
        quarter,
        batch_id,
        customer_code,
        customer_name,
        market_department,
        terminal_type,
        department_name,
        marketing_route,
        validation_status,
    )
    total = db.scalar(select(func.count()).select_from(CigarGradeRecord).where(where)) or 0
    items = db.execute(
        _result_query(where)
        .order_by(CigarGradeRecord.customer_code)
        .offset((page_num - 1) * pageSize)
        .limit(pageSize)
    ).all()
    return ok(
        page(
            [
                rec_out(record, result_year, result_quarter)
                for record, result_year, result_quarter in items
            ],
            page_num,
            pageSize,
            total,
        )
    )


@router.get("/summary")
def summary(
    batch_id: str, db: Session = Depends(get_db), _=Depends(require_permission("record:read"))
):
    rows = db.execute(
        select(CigarGradeRecord.terminal_type, func.count())
        .where(CigarGradeRecord.batch_id == batch_id)
        .group_by(CigarGradeRecord.terminal_type)
    ).all()
    return ok({k or "未知": v for k, v in rows})


@router.get("/filter-options")
def filter_options(db: Session = Depends(get_db), _=Depends(require_permission("record:read"))):
    market_departments = db.scalars(
        select(CigarGradeRecord.market_department)
        .where(
            CigarGradeRecord.market_department.is_not(None),
            func.trim(CigarGradeRecord.market_department) != "",
        )
        .distinct()
        .order_by(CigarGradeRecord.market_department)
    ).all()
    return ok({"marketDepartments": market_departments})


@router.get("/export")
def export_records(
    year: int | None = None,
    quarter: int | None = None,
    batch_id: str | None = None,
    customer_code: str | None = None,
    customer_name: str | None = None,
    market_department: str | None = None,
    terminal_type: str | None = None,
    department_name: str | None = None,
    marketing_route: str | None = None,
    validation_status: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_permission("export:data")),
):
    where = _record_where(
        db,
        year,
        quarter,
        batch_id,
        customer_code,
        customer_name,
        market_department,
        terminal_type,
        department_name,
        marketing_route,
        validation_status,
    )
    records = db.execute(_result_query(where).order_by(CigarGradeRecord.customer_code)).all()
    path = export_rows_to_xlsx_mapped(
        RESULT_COLUMNS,
        [
            rec_export_out(record, result_year, result_quarter)
            for record, result_year, result_quarter in records
        ],
        "cigar_records_",
        number_formats={"final_score": "0.000"},
    )
    write_audit(
        db,
        None,
        user.id,
        "EXPORT_RECORDS",
        "SUCCESS",
        "CIGAR_RECORD",
        batch_id,
        {
            "rowCount": len(records),
            "year": year,
            "quarter": quarter,
            "customerCode": customer_code,
            "customerName": customer_name,
            "marketDepartment": market_department,
            "terminalType": terminal_type,
            "departmentName": department_name,
            "marketingRoute": marketing_route,
            "validationStatus": validation_status,
        },
    )
    db.commit()
    return FileResponse(
        path,
        filename="雪茄分档明细表_导出.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/{record_id}")
def detail(
    record_id: str, db: Session = Depends(get_db), _=Depends(require_permission("record:read"))
):
    result = db.execute(_result_query(CigarGradeRecord.id == record_id)).one_or_none()
    if not result:
        raise AppError(ErrorCode.NOT_FOUND, "明细不存在", 404)
    record, result_year, result_quarter = result
    return ok(rec_out(record, result_year, result_quarter))
