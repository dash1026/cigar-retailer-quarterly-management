from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.errors import AppError, ErrorCode
from app.core.response import ok, page
from app.db.session import get_db
from app.domain.importer.excel_exporter import export_rows_to_xlsx_mapped
from app.models.entities import CigarGradeRecord, ImportBatch, ReportingPeriod, Retailer
from app.api.v1.records import format_decimal, format_final_score
from app.services.audit_service import write_audit

router = APIRouter(prefix="/retailers", tags=["retailers"])


RETAILER_COLUMNS = [
    ("客户编码", "customerCode"),
    ("客户名称", "currentCustomerName"),
    ("市场部", "marketDepartment"),
    ("所属部门", "currentDepartmentName"),
    ("所属营销线路", "currentMarketingRoute"),
    ("客户信用等级", "currentCreditGrade"),
    ("四项指标合计", "fourIndicatorScoreTotal"),
    ("经营能力得分(60%)", "businessWeightedScore"),
    ("诚信等级得分", "integrityScore"),
    ("最终得分", "finalScore"),
    ("雪茄当前档位", "currentCigarGrade"),
    ("客户基础信息匹配状态", "customerBaseMatchStatus"),
    ("最新季度", "latestPeriodCode"),
    ("是否有效", "isActive"),
]


def _latest_records(
    db: Session, retailer_ids: list[str]
) -> dict[str, tuple[CigarGradeRecord, str]]:
    if not retailer_ids:
        return {}
    rows = db.execute(
        select(CigarGradeRecord, ReportingPeriod.period_code)
        .join(ReportingPeriod, CigarGradeRecord.period_id == ReportingPeriod.id)
        .join(ImportBatch, CigarGradeRecord.batch_id == ImportBatch.id)
        .where(
            CigarGradeRecord.retailer_id.in_(retailer_ids),
            ImportBatch.is_current.is_(True),
        )
        .order_by(
            ReportingPeriod.year.desc(),
            ReportingPeriod.quarter.desc(),
            CigarGradeRecord.created_at.desc(),
        )
    ).all()
    latest: dict[str, tuple[CigarGradeRecord, str]] = {}
    for record, period_code in rows:
        if record.retailer_id:
            latest.setdefault(record.retailer_id, (record, period_code))
    return latest


def out(r: Retailer, latest: tuple[CigarGradeRecord, str] | None = None) -> dict:
    record, period_code = latest if latest else (None, None)
    return {
        "id": r.id,
        "customerCode": r.customer_code,
        "currentCustomerName": r.current_customer_name,
        "currentCreditGrade": record.credit_grade_snapshot if record else r.current_credit_grade,
        "marketDepartment": record.market_department if record else None,
        "currentDepartmentName": record.department_name if record else r.current_department_name,
        "currentMarketingRoute": record.marketing_route if record else r.current_marketing_route,
        "isActive": r.is_active,
        "latestPeriodCode": period_code,
        "fourIndicatorScoreTotal": format_decimal(record.four_indicator_score_total)
        if record
        else None,
        "businessWeightedScore": format_decimal(record.business_weighted_score) if record else None,
        "integrityScore": format_decimal(record.integrity_score) if record else None,
        "finalScore": format_final_score(record.final_score) if record else None,
        "currentCigarGrade": record.current_cigar_grade if record else None,
        "customerBaseMatchStatus": record.customer_base_match_status if record else None,
    }


@router.get("")
def list_retailers(
    q: str | None = None,
    page_num: int = 1,
    pageSize: int = 20,
    db: Session = Depends(get_db),
    _=Depends(require_permission("retailer:read")),
):
    stmt = select(Retailer)
    if q:
        stmt = stmt.where(
            (Retailer.customer_code.ilike(f"%{q}%"))
            | (Retailer.current_customer_name.ilike(f"%{q}%"))
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(Retailer.customer_code).offset((page_num - 1) * pageSize).limit(pageSize)
    ).all()
    latest = _latest_records(db, [row.id for row in rows])
    return ok(page([out(row, latest.get(row.id)) for row in rows], page_num, pageSize, total))


@router.get("/export")
def export_retailers(
    q: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_permission("export:data")),
):
    stmt = select(Retailer)
    if q:
        stmt = stmt.where(
            (Retailer.customer_code.ilike(f"%{q}%"))
            | (Retailer.current_customer_name.ilike(f"%{q}%"))
        )
    retailers = db.scalars(stmt.order_by(Retailer.customer_code)).all()
    latest = _latest_records(db, [retailer.id for retailer in retailers])
    rows = [out(retailer, latest.get(retailer.id)) for retailer in retailers]
    path = export_rows_to_xlsx_mapped(
        RETAILER_COLUMNS,
        rows,
        "retailers_",
        number_formats={"finalScore": "0.000"},
    )
    write_audit(
        db,
        None,
        user.id,
        "EXPORT_RETAILERS",
        "SUCCESS",
        "RETAILER",
        None,
        {"rowCount": len(rows), "q": q},
    )
    db.commit()
    return FileResponse(
        path,
        filename="零售户档案_导出.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/{retailer_id}")
def get_retailer(
    retailer_id: str, db: Session = Depends(get_db), _=Depends(require_permission("retailer:read"))
):
    retailer = db.get(Retailer, retailer_id)
    if not retailer:
        raise AppError(ErrorCode.RETAILER_NOT_FOUND, "零售户不存在", 404)
    return ok(out(retailer, _latest_records(db, [retailer.id]).get(retailer.id)))


@router.get("/by-code/{customer_code}")
def by_code(
    customer_code: str,
    db: Session = Depends(get_db),
    _=Depends(require_permission("retailer:read")),
):
    retailer = db.scalar(select(Retailer).where(Retailer.customer_code == customer_code))
    if not retailer:
        raise AppError(ErrorCode.RETAILER_NOT_FOUND, "零售户不存在", 404)
    return ok(out(retailer, _latest_records(db, [retailer.id]).get(retailer.id)))


@router.get("/{retailer_id}/history")
def history(
    retailer_id: str, db: Session = Depends(get_db), _=Depends(require_permission("retailer:read"))
):
    rows = db.execute(
        select(CigarGradeRecord, ReportingPeriod.period_code)
        .join(ReportingPeriod, CigarGradeRecord.period_id == ReportingPeriod.id)
        .join(ImportBatch, CigarGradeRecord.batch_id == ImportBatch.id)
        .where(CigarGradeRecord.retailer_id == retailer_id, ImportBatch.is_current.is_(True))
        .order_by(ReportingPeriod.year, ReportingPeriod.quarter)
    ).all()
    return ok(
        [
            {
                "periodCode": p,
                "customerName": r.customer_name,
                "creditGrade": r.credit_grade_snapshot,
                "marketDepartment": r.market_department,
                "departmentName": r.department_name,
                "purchaseQuantity": format_decimal(r.purchase_quantity),
                "purchaseAmount": format_decimal(r.purchase_amount),
                "operatingSpecificationCount": format_decimal(r.operating_specification_count),
                "fourIndicatorScoreTotal": format_decimal(r.four_indicator_score_total),
                "businessWeightedScore": format_decimal(r.business_weighted_score),
                "integrityScore": format_decimal(r.integrity_score),
                "finalScore": format_final_score(r.final_score),
                "customerBaseMatchStatus": r.customer_base_match_status,
                "terminalType": r.terminal_type,
                "currentCigarGrade": r.current_cigar_grade,
                "previousCigarGrade": r.previous_cigar_grade,
            }
            for r, p in rows
        ]
    )


@router.get("/{retailer_id}/trend")
def trend(
    retailer_id: str, db: Session = Depends(get_db), _=Depends(require_permission("retailer:read"))
):
    return history(retailer_id, db, _)
