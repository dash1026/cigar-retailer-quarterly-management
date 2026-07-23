from decimal import Decimal

from app.domain.importer.calculator import (
    credit_integrity_score,
    terminal_type_from_purchase_quantity,
)
from app.domain.importer.models import CustomerBaseRow, ScoringRow
from app.domain.importer.calculator import calculate_record


def _row(**overrides):
    base = dict(
        sheet_name="Sheet1",
        row_number=3,
        execution_date=None,
        previous_grading_date=None,
        customer_code="001",
        customer_name="客户A",
        department_name="部门",
        marketing_route="线路",
        original_total_score=Decimal("99"),
        calculated_cigar_grade="A档",
        current_cigarette_grade="10",
        current_cigar_grade="A档",
        previous_cigar_grade="B档",
        purchase_quantity=Decimal("193"),
        purchase_quantity_score=Decimal("5"),
        tasting_area=None,
        tasting_area_score=None,
        domestic_mid_high_purchase_amount=Decimal("57030"),
        domestic_mid_high_amount_score=Decimal("30"),
        operating_specification_count=Decimal("45"),
        operating_specification_score=Decimal("10"),
        display_area=None,
        display_area_score=None,
        has_display_area=None,
        has_display_area_score=None,
        storage_facility=None,
        storage_facility_score=None,
        purchase_amount=Decimal("133359.3"),
        purchase_amount_score=Decimal("10"),
        professional_ability=None,
        professional_ability_score=None,
    )
    base.update(overrides)
    return ScoringRow(**base)


def test_credit_integrity_score():
    assert credit_integrity_score("A") == Decimal("10")
    assert credit_integrity_score(" aa ") == Decimal("10")
    assert credit_integrity_score("AAA") == Decimal("10")
    assert credit_integrity_score("B") == Decimal("0")


def test_acceptance_calculation():
    base = CustomerBaseRow("Sheet1", 3, "001", "客户A", "AAA")
    result = calculate_record(_row(), base)
    assert result.four_indicator_score_total == Decimal("55")
    assert result.business_weighted_score == Decimal("33.00")
    assert result.integrity_score == Decimal("10")
    assert result.final_score == Decimal("43.00")
    assert result.terminal_type == "规模终端"
    assert result.scoring.original_total_score == Decimal("99")


def test_missing_indicator_failed_not_zero():
    result = calculate_record(
        _row(purchase_amount_score=None), CustomerBaseRow("Sheet1", 3, "001", "客户A", "A")
    )
    assert result.validation_status == "FAILED"
    assert result.final_score is None
    assert "购进金额指标得分" in result.validation_message


def test_terminal_type_rules():
    assert terminal_type_from_purchase_quantity(Decimal("0")) == ("普通终端", None)
    assert terminal_type_from_purchase_quantity(Decimal("0.01")) == ("规模终端", None)
    assert terminal_type_from_purchase_quantity(None)[1] == "购进量为空"
    assert terminal_type_from_purchase_quantity(Decimal("-1"))[1] == "购进量小于0"
