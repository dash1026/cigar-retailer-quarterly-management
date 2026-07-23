from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.response import ok
from app.db.session import get_db
from app.domain.importer.excel_exporter import export_rows_to_xlsx
from app.api.v1.records import format_decimal
from app.services.audit_service import write_audit

router = APIRouter(prefix="/comparisons", tags=["comparisons"])

SCORE_FIELDS = {"base_final_score", "compare_final_score", "final_score_delta"}


def comparison_out(row) -> dict:
    output = dict(row)
    for key in SCORE_FIELDS:
        if output.get(key) is not None:
            output[key] = format_decimal(output[key])
    return output


COMPARE_SQL = """
WITH base_batch AS (
  SELECT b.id FROM import_batches b JOIN reporting_periods p ON p.id=b.period_id
  WHERE p.period_code=:base_period AND b.is_current IS TRUE LIMIT 1
), cmp_batch AS (
  SELECT b.id FROM import_batches b JOIN reporting_periods p ON p.id=b.period_id
  WHERE p.period_code=:compare_period AND b.is_current IS TRUE LIMIT 1
), b AS (
  SELECT * FROM cigar_grade_records WHERE batch_id=(SELECT id FROM base_batch)
), c AS (
  SELECT * FROM cigar_grade_records WHERE batch_id=(SELECT id FROM cmp_batch)
)
SELECT
  COALESCE(c.customer_code,b.customer_code) AS customer_code,
  b.customer_name AS base_customer_name,
  c.customer_name AS compare_customer_name,
  COALESCE(c.department_name,b.department_name) AS department_name,
  COALESCE(c.marketing_route,b.marketing_route) AS marketing_route,
  b.purchase_quantity AS base_purchase_quantity,
  c.purchase_quantity AS compare_purchase_quantity,
  c.purchase_quantity - b.purchase_quantity AS purchase_quantity_delta,
  CASE WHEN b.purchase_quantity IS NULL OR b.purchase_quantity = 0 THEN NULL ELSE (c.purchase_quantity-b.purchase_quantity)/b.purchase_quantity END AS purchase_quantity_rate,
  b.terminal_type AS base_terminal_type,
  c.terminal_type AS compare_terminal_type,
  CASE
    WHEN b.customer_code IS NULL THEN '本季度新增'
    WHEN c.customer_code IS NULL THEN '本季度流失'
    WHEN b.terminal_type='普通终端' AND c.terminal_type='规模终端' THEN '普通终端 -> 规模终端'
    WHEN b.terminal_type='规模终端' AND c.terminal_type='普通终端' THEN '规模终端 -> 普通终端'
    ELSE '终端类型未变化'
  END AS terminal_type_change,
  b.credit_grade_snapshot AS base_credit_grade,
  c.credit_grade_snapshot AS compare_credit_grade,
  CASE WHEN COALESCE(b.credit_grade_snapshot,'') = COALESCE(c.credit_grade_snapshot,'') THEN '未变化' ELSE '变化' END AS credit_grade_change,
  b.final_score AS base_final_score,
  c.final_score AS compare_final_score,
  c.final_score - b.final_score AS final_score_delta,
  b.current_cigar_grade AS base_cigar_grade,
  c.current_cigar_grade AS compare_cigar_grade,
  CASE WHEN COALESCE(b.current_cigar_grade,'') = COALESCE(c.current_cigar_grade,'') THEN '未变化' ELSE '变化' END AS cigar_grade_change
FROM b FULL OUTER JOIN c ON b.customer_code=c.customer_code
WHERE (:change_type IS NULL OR
  CASE
    WHEN b.customer_code IS NULL THEN '本季度新增'
    WHEN c.customer_code IS NULL THEN '本季度流失'
    WHEN b.terminal_type='普通终端' AND c.terminal_type='规模终端' THEN '普通终端 -> 规模终端'
    WHEN b.terminal_type='规模终端' AND c.terminal_type='普通终端' THEN '规模终端 -> 普通终端'
    ELSE '终端类型未变化'
  END = :change_type)
ORDER BY customer_code
LIMIT :limit OFFSET :offset
"""


@router.get("/terminal-type")
def terminal_type(
    base_period: str,
    compare_period: str,
    change_type: str | None = None,
    page: int = 1,
    pageSize: int = 20,
    db: Session = Depends(get_db),
    user=Depends(require_permission("comparison:read")),
):
    rows = (
        db.execute(
            text(COMPARE_SQL),
            {
                "base_period": base_period,
                "compare_period": compare_period,
                "change_type": change_type,
                "limit": pageSize,
                "offset": (page - 1) * pageSize,
            },
        )
        .mappings()
        .all()
    )
    write_audit(
        db,
        None,
        user.id,
        "COMPARE_PERIODS",
        "SUCCESS",
        "PERIOD_COMPARISON",
        None,
        {"basePeriod": base_period, "comparePeriod": compare_period, "changeType": change_type},
    )
    db.commit()
    return ok({"items": [comparison_out(r) for r in rows], "page": page, "pageSize": pageSize})


@router.get("/summary")
def comparison_summary(
    base_period: str,
    compare_period: str,
    db: Session = Depends(get_db),
    _=Depends(require_permission("comparison:read")),
):
    rows = db.execute(
        text(
            f"SELECT terminal_type_change, count(*) FROM ({COMPARE_SQL.replace('LIMIT :limit OFFSET :offset', '')}) q GROUP BY terminal_type_change"
        ),
        {"base_period": base_period, "compare_period": compare_period, "change_type": None},
    ).all()
    return ok({k: v for k, v in rows})


@router.get("/export")
def export_comparison(
    base_period: str,
    compare_period: str,
    change_type: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_permission("export:data")),
):
    rows = (
        db.execute(
            text(COMPARE_SQL),
            {
                "base_period": base_period,
                "compare_period": compare_period,
                "change_type": change_type,
                "limit": 100000,
                "offset": 0,
            },
        )
        .mappings()
        .all()
    )
    headers = list(rows[0].keys()) if rows else ["customer_code", "terminal_type_change"]
    path = export_rows_to_xlsx(headers, [comparison_out(r) for r in rows], "comparison_")
    write_audit(
        db,
        None,
        user.id,
        "EXPORT_COMPARISON",
        "SUCCESS",
        "PERIOD_COMPARISON",
        None,
        {"basePeriod": base_period, "comparePeriod": compare_period, "rowCount": len(rows)},
    )
    db.commit()
    return FileResponse(
        path,
        filename=f"季度比较_{base_period}_{compare_period}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
