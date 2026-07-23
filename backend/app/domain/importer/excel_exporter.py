from collections.abc import Iterable
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

FORMULA_PREFIXES = ("=", "+", "-", "@")
TEXT_FIELDS = {"customer_code", "客户编码", "许可证号"}


def safe_excel_value(header: str, value: Any) -> Any:
    if value is None:
        return None
    if header in TEXT_FIELDS:
        return str(value)
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def export_rows_to_xlsx(
    headers: list[str], rows: Iterable[dict[str, Any]], filename_prefix: str
) -> Path:
    return export_rows_to_xlsx_mapped(
        [(header, header) for header in headers], rows, filename_prefix
    )


def export_rows_to_xlsx_mapped(
    columns: list[tuple[str, str]],
    rows: Iterable[dict[str, Any]],
    filename_prefix: str,
    number_formats: dict[str, str] | None = None,
) -> Path:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "导出结果"
    headers = [label for label, _ in columns]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="344054")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in rows:
        ws.append([safe_excel_value(label, row.get(key)) for label, key in columns])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for idx, header in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = min(max(len(header) + 4, 12), 36)
    for header in TEXT_FIELDS:
        if header in headers:
            col_idx = headers.index(header) + 1
            for column_cells in ws.iter_cols(min_col=col_idx, max_col=col_idx, min_row=2):
                for item in column_cells:
                    item.number_format = "@"
    for index, (_, key) in enumerate(columns, start=1):
        number_format = (number_formats or {}).get(key)
        if number_format:
            for column_cells in ws.iter_cols(min_col=index, max_col=index, min_row=2):
                for item in column_cells:
                    item.number_format = number_format
    tmp = NamedTemporaryFile(prefix=filename_prefix, suffix=".xlsx", delete=False)
    tmp.close()
    path = Path(tmp.name)
    wb.save(path)
    return path
