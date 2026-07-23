from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.errors import AppError, ErrorCode
from app.core.response import ok
from app.db.session import get_db
from app.models.entities import ReportingPeriod
from app.models.entities import User
from app.services.audit_service import write_audit
from app.services.period_service import create_period

router = APIRouter(prefix="/periods", tags=["periods"])


class PeriodIn(BaseModel):
    year: int = Field(ge=2000, le=2100)
    quarter: int = Field(ge=1, le=4)


def out(p: ReportingPeriod) -> dict:
    return {
        "id": p.id,
        "year": p.year,
        "quarter": p.quarter,
        "periodCode": p.period_code,
        "startDate": str(p.start_date),
        "endDate": str(p.end_date),
        "status": p.status,
    }


@router.get("")
def list_periods(db: Session = Depends(get_db), _=Depends(require_permission("record:read"))):
    return ok(
        [
            out(x)
            for x in db.scalars(
                select(ReportingPeriod).order_by(
                    ReportingPeriod.year.desc(), ReportingPeriod.quarter.desc()
                )
            ).all()
        ]
    )


@router.post("")
def create(
    payload: PeriodIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("period:manage")),
):
    p = create_period(db, payload.year, payload.quarter)
    write_audit(
        db,
        request,
        user.id,
        "CREATE_PERIOD",
        "SUCCESS",
        "REPORTING_PERIOD",
        p.id,
        {"periodCode": p.period_code},
    )
    db.commit()
    return ok(out(p))


@router.get("/{period_id}")
def get(
    period_id: str, db: Session = Depends(get_db), _=Depends(require_permission("record:read"))
):
    p = db.get(ReportingPeriod, period_id)
    if not p:
        raise AppError(ErrorCode.PERIOD_NOT_FOUND, "季度不存在", 404)
    return ok(out(p))


@router.patch("/{period_id}")
def patch(
    period_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    _=Depends(require_permission("period:manage")),
):
    p = db.get(ReportingPeriod, period_id)
    if not p:
        raise AppError(ErrorCode.PERIOD_NOT_FOUND, "季度不存在", 404)
    if "status" in payload:
        p.status = payload["status"]
    db.commit()
    return ok(out(p))


@router.post("/{period_id}/close")
def close(
    period_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("period:manage")),
):
    p = db.get(ReportingPeriod, period_id)
    if not p:
        raise AppError(ErrorCode.PERIOD_NOT_FOUND, "季度不存在", 404)
    p.status = "CLOSED"
    write_audit(db, request, user.id, "CLOSE_PERIOD", "SUCCESS", "REPORTING_PERIOD", p.id)
    db.commit()
    return ok(out(p))


@router.post("/{period_id}/reopen")
def reopen(
    period_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("period:manage")),
):
    p = db.get(ReportingPeriod, period_id)
    if not p:
        raise AppError(ErrorCode.PERIOD_NOT_FOUND, "季度不存在", 404)
    p.status = "OPEN"
    write_audit(db, request, user.id, "REOPEN_PERIOD", "SUCCESS", "REPORTING_PERIOD", p.id)
    db.commit()
    return ok(out(p))


@router.post("/{period_id}/archive")
def archive(
    period_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("period:manage")),
):
    p = db.get(ReportingPeriod, period_id)
    if not p:
        raise AppError(ErrorCode.PERIOD_NOT_FOUND, "季度不存在", 404)
    p.status = "ARCHIVED"
    write_audit(db, request, user.id, "ARCHIVE_PERIOD", "SUCCESS", "REPORTING_PERIOD", p.id)
    db.commit()
    return ok(out(p))
