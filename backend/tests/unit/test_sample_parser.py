from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
import pytest

from app.domain.importer.customer_file_parser import parse_customer_file
from app.domain.importer.matcher import match_and_calculate
from app.domain.importer.scoring_file_parser import parse_scoring_file
from app.domain.importer import scoring_file_parser

ROOT = Path("/home/leon/Xueja_project")
CUSTOMER = ROOT / "客户基础信息表（国标）20260710153420.xlsx"
SCORING = ROOT / "雪茄分档明细表（新）0630.xlsx"


def _trim_sample(source: Path, target: Path, keep_rows: int = 5) -> Path:
    wb = load_workbook(source, data_only=False, read_only=False)
    ws = wb.worksheets[0]
    if ws.max_row > keep_rows:
        ws.delete_rows(keep_rows + 1, ws.max_row - keep_rows)
    wb.save(target)
    return target


@pytest.mark.skipif(
    not CUSTOMER.exists() or not SCORING.exists(), reason="sample files are not present"
)
def test_real_sample_headers_parse_business_rows_and_duplicate_scores(tmp_path):
    customers = parse_customer_file(_trim_sample(CUSTOMER, tmp_path / "customer.xlsx"))
    scoring = parse_scoring_file(_trim_sample(SCORING, tmp_path / "scoring.xlsx"))
    assert len(customers) == 3
    assert len(scoring) == 3
    assert customers[0].market_department == "玉泉区市场部（市场部）"
    first = scoring[0]
    assert first.row_number == 3
    assert first.customer_code == "150102110939"
    assert first.purchase_quantity == Decimal("193")
    assert first.purchase_quantity_score == Decimal("5")
    assert first.domestic_mid_high_amount_score == Decimal("30")
    assert first.operating_specification_score == Decimal("10")
    assert first.purchase_amount_score == Decimal("10")
    assert any(key.startswith("13:指标得分") for key in first.raw_data)
    assert any(key.startswith("29:指标得分") for key in first.raw_data)
    calculated = match_and_calculate(customers, scoring)
    assert calculated[0].four_indicator_score_total == Decimal("55")
    assert calculated[0].business_weighted_score == Decimal("33.00")
    assert calculated[0].terminal_type == "规模终端"


@pytest.mark.skipif(not SCORING.exists(), reason="sample files are not present")
def test_scoring_parser_streams_workbook_twice(monkeypatch, tmp_path):
    sample = _trim_sample(SCORING, tmp_path / "scoring.xlsx")
    actual_load_workbook = scoring_file_parser.load_workbook
    calls: list[dict[str, object]] = []

    def tracked_load_workbook(*args, **kwargs):
        calls.append(kwargs)
        return actual_load_workbook(*args, **kwargs)

    monkeypatch.setattr(scoring_file_parser, "load_workbook", tracked_load_workbook)
    assert len(parse_scoring_file(sample)) == 3
    assert len(calls) == 2
    assert all(call["read_only"] is True for call in calls)
