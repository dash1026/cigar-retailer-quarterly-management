from app.domain.importer.calculator import calculate_record
from app.domain.importer.models import CalculatedRecord, CustomerBaseRow, ScoringRow


def match_and_calculate(
    customer_rows: list[CustomerBaseRow], scoring_rows: list[ScoringRow]
) -> list[CalculatedRecord]:
    customer_by_code = {row.customer_code: row for row in customer_rows}
    return [calculate_record(row, customer_by_code.get(row.customer_code)) for row in scoring_rows]
