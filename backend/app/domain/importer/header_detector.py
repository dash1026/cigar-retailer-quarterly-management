from dataclasses import dataclass
from typing import Any

from app.domain.importer.exceptions import ExcelStructureError
from app.domain.importer.value_parser import normalize_header


@dataclass(frozen=True)
class HeaderMap:
    header_row: int
    columns: dict[str, int]
    display_headers: dict[int, str]


def _row_headers(ws: Any, row: int) -> dict[int, str]:
    return {c: normalize_header(ws.cell(row, c).value) for c in range(1, ws.max_column + 1)}


def find_header_row(ws: Any, required: list[str]) -> HeaderMap:
    normalized_required = [normalize_header(x) for x in required]
    for r in range(1, min(ws.max_row, 10) + 1):
        headers = _row_headers(ws, r)
        values = set(headers.values())
        if all(item in values for item in normalized_required):
            columns: dict[str, int] = {}
            for col, header in headers.items():
                if header and header not in columns:
                    columns[header] = col
            return HeaderMap(r, columns, headers)
    raise ExcelStructureError(f"前10行内未找到必要表头: {', '.join(required)}")


def find_right_indicator_score(headers: dict[int, str], business_header: str) -> int:
    target = normalize_header(business_header)
    business_cols = [col for col, header in headers.items() if header == target]
    if not business_cols:
        raise ExcelStructureError(f"未找到业务字段: {business_header}")
    start = business_cols[0] + 1
    for col in range(start, max(headers) + 1):
        header = headers.get(col, "")
        if header == "指标得分":
            return col
        if header and col != start:
            # Stop only after passing the immediately adjacent score search window.
            continue
    raise ExcelStructureError(f"未找到 {business_header} 右侧的指标得分列")


def build_scoring_columns(ws: Any) -> HeaderMap:
    required = [
        "客户编码",
        "客户名称",
        "购进量",
        "国产中高端雪茄烟购进金额",
        "经营规格数",
        "购进金额",
    ]
    base = find_header_row(ws, required)
    headers = base.display_headers
    semantic = dict(base.columns)
    mapping = {
        "购进量指标得分": "购进量",
        "品鉴区面积指标得分": "品鉴区面积",
        "国产中高端雪茄烟购进金额指标得分": "国产中高端雪茄烟购进金额",
        "经营规格数指标得分": "经营规格数",
        "陈列区面积指标得分": "陈列区面积",
        "展示区指标得分": "是否具有展示区",
        "储养设施指标得分": "储养设施",
        "购进金额指标得分": "购进金额",
        "专业经营能力指标得分": "专业经营能力",
    }
    for semantic_name, business_name in mapping.items():
        semantic[semantic_name] = find_right_indicator_score(headers, business_name)
    return HeaderMap(base.header_row, semantic, headers)


def cell_value(row: dict[int, Any], col: int | None) -> Any:
    return row.get(col) if col else None
