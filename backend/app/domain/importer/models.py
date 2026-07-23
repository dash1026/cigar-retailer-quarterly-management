from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class ParsedRow:
    sheet_name: str
    source_row_number: int
    raw_data: dict[str, Any]
    normalized_data: dict[str, Any]
    validation_status: str = "SUCCESS"
    validation_message: str = ""


@dataclass
class CustomerBaseRow:
    sheet_name: str
    row_number: int
    customer_code: str
    customer_name: str | None
    credit_grade: str | None
    market_department: str | None = None


@dataclass
class ScoringRow:
    sheet_name: str
    row_number: int
    execution_date: date | None
    previous_grading_date: date | None
    customer_code: str
    customer_name: str | None
    department_name: str | None
    marketing_route: str | None
    original_total_score: Decimal | None
    calculated_cigar_grade: str | None
    current_cigarette_grade: str | None
    current_cigar_grade: str | None
    previous_cigar_grade: str | None
    purchase_quantity: Decimal | None
    purchase_quantity_score: Decimal | None
    tasting_area: Decimal | None
    tasting_area_score: Decimal | None
    domestic_mid_high_purchase_amount: Decimal | None
    domestic_mid_high_amount_score: Decimal | None
    operating_specification_count: Decimal | None
    operating_specification_score: Decimal | None
    display_area: Decimal | None
    display_area_score: Decimal | None
    has_display_area: str | None
    has_display_area_score: Decimal | None
    storage_facility: str | None
    storage_facility_score: Decimal | None
    purchase_amount: Decimal | None
    purchase_amount_score: Decimal | None
    professional_ability: str | None
    professional_ability_score: Decimal | None
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class CalculatedRecord:
    scoring: ScoringRow
    base_customer_name: str | None
    credit_grade: str | None
    integrity_score: Decimal
    four_indicator_score_total: Decimal | None
    business_weighted_score: Decimal | None
    final_score: Decimal | None
    terminal_type: str | None
    validation_status: str
    validation_message: str
