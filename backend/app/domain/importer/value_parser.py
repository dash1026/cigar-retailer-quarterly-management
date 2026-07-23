from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

INVALID_NUMBER_MARKERS = {"", "-", "N/A", "NA", "NULL", "NONE", "错误单元格"}


def clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def normalize_header(value: Any) -> str:
    text = "" if value is None else str(value)
    text = text.strip().replace("\n", "").replace("\r", "")
    text = " ".join(text.split())
    return (
        text.replace("（", "(")
        .replace("）", ")")
        .replace("：", ":")
        .replace("，", ",")
        .replace("　", " ")
    )


def parse_decimal(
    value: Any, field_name: str, required: bool = False
) -> tuple[Decimal | None, str | None]:
    if value is None:
        return (None, f"{field_name}为空") if required else (None, None)
    if isinstance(value, Decimal):
        return value, None
    if isinstance(value, (int,)):
        return Decimal(value), None
    text = str(value).strip().replace(",", "")
    if text.upper() in INVALID_NUMBER_MARKERS:
        return (None, f"{field_name}为空或无效") if required else (None, None)
    try:
        return Decimal(text), None
    except (InvalidOperation, ValueError):
        return None, f"{field_name}不是有效数字"


def parse_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def decimal_to_json(value: Decimal | None) -> str | None:
    return None if value is None else str(value)
