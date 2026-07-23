from decimal import Decimal

from app.domain.importer.value_parser import normalize_header, parse_decimal


def test_parse_decimal_supported_formats():
    assert parse_decimal("1,234.56", "金额")[0] == Decimal("1234.56")
    assert parse_decimal(" 123.45 ", "金额")[0] == Decimal("123.45")


def test_parse_decimal_invalid_required():
    value, error = parse_decimal("-", "金额", required=True)
    assert value is None
    assert error


def test_normalize_header():
    assert normalize_header(" 指标\n得分（分） ") == "指标得分(分)"
