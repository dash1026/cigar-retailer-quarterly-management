from decimal import Decimal
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from app.domain.importer.customer_file_parser import is_tail_row
from app.domain.importer.exceptions import ExcelStructureError, FormulaCacheMissingError
from app.domain.importer.header_detector import build_scoring_columns
from app.domain.importer.models import ScoringRow
from app.domain.importer.value_parser import clean_text, decimal_to_json, parse_date, parse_decimal


def _cell_value(values: tuple[Any, ...], cols: dict[str, int], name: str) -> Any:
    col = cols.get(name)
    return values[col - 1] if col is not None else None


def _raw_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return decimal_to_json(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _formula_cache_guard(
    path: Path, values_ws: Any, target_columns: set[int], header_row: int
) -> None:
    wb_formula = load_workbook(path, data_only=False, read_only=True)
    try:
        formula_ws = wb_formula.worksheets[0]
        max_col = max(target_columns)
        formula_rows = formula_ws.iter_rows(
            min_row=header_row + 1, max_col=max_col, values_only=False
        )
        value_rows = values_ws.iter_rows(min_row=header_row + 1, max_col=max_col, values_only=False)
        for formula_row, value_row in zip(formula_rows, value_rows, strict=False):
            for column in target_columns:
                formula_cell = formula_row[column - 1]
                if formula_cell.data_type == "f" and value_row[column - 1].value is None:
                    raise FormulaCacheMissingError(
                        "目标 Excel 包含尚未计算的公式，请先使用 Excel 或 LibreOffice "
                        "打开并保存后重新上传。"
                    )
    finally:
        wb_formula.close()


def parse_scoring_file(path: Path) -> list[ScoringRow]:
    wb = load_workbook(path, data_only=True, read_only=True)
    try:
        if len(wb.worksheets) > 10:
            raise ExcelStructureError("工作表数量超过限制")
        ws = wb.worksheets[0]
        header = build_scoring_columns(ws)
        cols = header.columns
        required_score_cols = {
            cols["购进量指标得分"],
            cols["国产中高端雪茄烟购进金额指标得分"],
            cols["经营规格数指标得分"],
            cols["购进金额指标得分"],
        }
        _formula_cache_guard(path, ws, required_score_cols, header.header_row)
        raw_keys: list[str] = []
        duplicate_counter: dict[str, int] = {}
        for column in range(1, ws.max_column + 1):
            name = header.display_headers.get(column, f"列{column}") or f"列{column}"
            duplicate_counter[name] = duplicate_counter.get(name, 0) + 1
            key = name if duplicate_counter[name] == 1 else f"{name}_{duplicate_counter[name]}"
            raw_keys.append(f"{column}:{key}")

        rows: list[ScoringRow] = []
        seen: set[str] = set()
        for row_number, values in enumerate(
            ws.iter_rows(min_row=header.header_row + 1, values_only=True),
            start=header.header_row + 1,
        ):
            values = tuple(values)
            if all(v in (None, "") for v in values) or is_tail_row(values):
                continue
            code = clean_text(values[cols["客户编码"] - 1])
            if not code:
                continue
            if code in seen:
                raise ExcelStructureError(f"雪茄分档明细表存在重复客户编码: {code}")
            seen.add(code)

            def dec(name: str, required: bool = False) -> Decimal | None:
                return parse_decimal(values[cols[name] - 1], name, required=required)[0]

            raw_data = {
                key: _raw_value(value) for key, value in zip(raw_keys, values, strict=False)
            }
            rows.append(
                ScoringRow(
                    sheet_name=ws.title,
                    row_number=row_number,
                    execution_date=parse_date(_cell_value(values, cols, "执行日期")),
                    previous_grading_date=parse_date(_cell_value(values, cols, "上次测档日期")),
                    customer_code=code,
                    customer_name=clean_text(values[cols["客户名称"] - 1]),
                    department_name=clean_text(_cell_value(values, cols, "所属部门")),
                    marketing_route=clean_text(_cell_value(values, cols, "所属营销线路")),
                    original_total_score=dec("总得分") if "总得分" in cols else None,
                    calculated_cigar_grade=clean_text(_cell_value(values, cols, "雪茄测算档位")),
                    current_cigarette_grade=clean_text(_cell_value(values, cols, "当前卷烟档位")),
                    current_cigar_grade=clean_text(_cell_value(values, cols, "雪茄当前档位")),
                    previous_cigar_grade=clean_text(_cell_value(values, cols, "雪茄上次档位")),
                    purchase_quantity=dec("购进量"),
                    purchase_quantity_score=dec("购进量指标得分"),
                    tasting_area=dec("品鉴区面积") if "品鉴区面积" in cols else None,
                    tasting_area_score=dec("品鉴区面积指标得分"),
                    domestic_mid_high_purchase_amount=dec("国产中高端雪茄烟购进金额"),
                    domestic_mid_high_amount_score=dec("国产中高端雪茄烟购进金额指标得分"),
                    operating_specification_count=dec("经营规格数"),
                    operating_specification_score=dec("经营规格数指标得分"),
                    display_area=dec("陈列区面积") if "陈列区面积" in cols else None,
                    display_area_score=dec("陈列区面积指标得分"),
                    has_display_area=clean_text(_cell_value(values, cols, "是否具有展示区")),
                    has_display_area_score=dec("展示区指标得分"),
                    storage_facility=clean_text(_cell_value(values, cols, "储养设施")),
                    storage_facility_score=dec("储养设施指标得分"),
                    purchase_amount=dec("购进金额"),
                    purchase_amount_score=dec("购进金额指标得分"),
                    professional_ability=clean_text(_cell_value(values, cols, "专业经营能力")),
                    professional_ability_score=dec("专业经营能力指标得分"),
                    raw_data=raw_data,
                )
            )
        if not rows:
            raise ExcelStructureError("雪茄分档明细表没有有效业务数据")
        return rows
    finally:
        wb.close()
