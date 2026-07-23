from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorCode
from app.models.entities import ReportingPeriod


def quarter_dates(year: int, quarter: int) -> tuple[date, date]:
    if quarter == 1:
        return date(year, 1, 1), date(year, 3, 31)
    if quarter == 2:
        return date(year, 4, 1), date(year, 6, 30)
    if quarter == 3:
        return date(year, 7, 1), date(year, 9, 30)
    if quarter == 4:
        return date(year, 10, 1), date(year, 12, 31)
    raise AppError(ErrorCode.PARAM_ERROR, "quarter 只能为 1、2、3、4")


def get_or_create_period(db: Session, year: int, quarter: int) -> ReportingPeriod:
    period = db.scalar(
        select(ReportingPeriod).where(
            ReportingPeriod.year == year, ReportingPeriod.quarter == quarter
        )
    )
    if period:
        return period
    start, end = quarter_dates(year, quarter)
    period = ReportingPeriod(
        year=year,
        quarter=quarter,
        period_code=f"{year}-Q{quarter}",
        start_date=start,
        end_date=end,
        status="OPEN",
    )
    db.add(period)
    db.flush()
    return period


def create_period(db: Session, year: int, quarter: int) -> ReportingPeriod:
    if db.scalar(
        select(ReportingPeriod).where(
            ReportingPeriod.year == year, ReportingPeriod.quarter == quarter
        )
    ):
        raise AppError(ErrorCode.PARAM_ERROR, "季度已存在")
    return get_or_create_period(db, year, quarter)
