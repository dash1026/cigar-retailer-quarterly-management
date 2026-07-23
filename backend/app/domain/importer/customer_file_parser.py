from pathlib import Path
from collections.abc import Sequence

from openpyxl import load_workbook

from app.domain.importer.exceptions import ExcelStructureError
from app.domain.importer.header_detector import find_header_row
from app.domain.importer.models import CustomerBaseRow
from app.domain.importer.value_parser import clean_text


def is_tail_row(values: Sequence[object]) -> bool:
    text = " ".join(str(v) for v in values if v is not None)
    return "制表人" in text or "制表日期" in text or "合计" in text


def parse_customer_file(path: Path) -> list[CustomerBaseRow]:
    wb = load_workbook(path, data_only=True, read_only=True)
    try:
        if len(wb.worksheets) > 10:
            raise ExcelStructureError("工作表数量超过限制")
        ws = wb.worksheets[0]
        header = find_header_row(ws, ["许可证号", "客户名称", "信用等级"])
        rows: list[CustomerBaseRow] = []
        seen: set[str] = set()
        for row_number, values in enumerate(
            ws.iter_rows(min_row=header.header_row + 1, values_only=True),
            start=header.header_row + 1,
        ):
            if all(v in (None, "") for v in values) or is_tail_row(values):
                continue
            code = clean_text(values[header.columns["许可证号"] - 1])
            if not code:
                continue
            if code in seen:
                raise ExcelStructureError(f"客户基础信息表存在重复许可证号: {code}")
            seen.add(code)
            rows.append(
                CustomerBaseRow(
                    sheet_name=ws.title,
                    row_number=row_number,
                    customer_code=code,
                    customer_name=clean_text(values[header.columns["客户名称"] - 1]),
                    credit_grade=clean_text(values[header.columns["信用等级"] - 1]),
                    market_department=(
                        clean_text(values[header.columns["市场部"] - 1])
                        if "市场部" in header.columns
                        else None
                    ),
                )
            )
        if not rows:
            raise ExcelStructureError("客户基础信息表没有有效业务数据")
        return rows
    finally:
        wb.close()
