from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.response import ok
from app.db.session import get_db
from app.domain.importer.excel_exporter import export_rows_to_xlsx
from app.models.entities import CigarGradeRecord, ImportBatch, ReportingPeriod
from app.api.v1.records import format_decimal
from app.services.audit_service import write_audit

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _summary_data(period_code: str | None, db: Session) -> dict:
    stmt = select(ImportBatch).where(ImportBatch.is_current.is_(True)).join(ReportingPeriod)
    if period_code:
        stmt = stmt.where(ReportingPeriod.period_code == period_code)
    batch = db.scalar(stmt.order_by(ReportingPeriod.year.desc(), ReportingPeriod.quarter.desc()))
    if not batch:
        return {"currentBatch": None}
    total = (
        db.scalar(
            select(func.count())
            .select_from(CigarGradeRecord)
            .where(CigarGradeRecord.batch_id == batch.id)
        )
        or 0
    )
    scale = (
        db.scalar(
            select(func.count())
            .select_from(CigarGradeRecord)
            .where(
                CigarGradeRecord.batch_id == batch.id, CigarGradeRecord.terminal_type == "规模终端"
            )
        )
        or 0
    )
    normal = (
        db.scalar(
            select(func.count())
            .select_from(CigarGradeRecord)
            .where(
                CigarGradeRecord.batch_id == batch.id, CigarGradeRecord.terminal_type == "普通终端"
            )
        )
        or 0
    )
    avg = db.scalar(
        select(func.avg(CigarGradeRecord.final_score)).where(CigarGradeRecord.batch_id == batch.id)
    )
    return {
        "currentBatch": batch.batch_number,
        "totalRetailers": total,
        "normalTerminalCount": normal,
        "scaleTerminalCount": scale,
        "averageFinalScore": format_decimal(avg) if avg else None,
        "warningRows": batch.warning_rows,
        "failedRows": batch.failed_rows,
    }


@router.get("/summary")
def summary(
    period_code: str | None = None,
    db: Session = Depends(get_db),
    _=Depends(require_permission("record:read")),
):
    return ok(_summary_data(period_code, db))


@router.get("/export")
def export_summary(
    period_code: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_permission("export:data")),
):
    data = _summary_data(period_code, db)
    headers = [
        "currentBatch",
        "totalRetailers",
        "normalTerminalCount",
        "scaleTerminalCount",
        "averageFinalScore",
        "warningRows",
        "failedRows",
    ]
    path = export_rows_to_xlsx(headers, [data], "dashboard_")
    write_audit(
        db,
        None,
        user.id,
        "EXPORT_DASHBOARD",
        "SUCCESS",
        "DASHBOARD",
        None,
        {"periodCode": period_code},
    )
    db.commit()
    return FileResponse(
        path,
        filename="仪表盘汇总_导出.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
