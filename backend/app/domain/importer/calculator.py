from decimal import Decimal

from app.domain.importer.models import CalculatedRecord, CustomerBaseRow, ScoringRow

BUSINESS_WEIGHT = Decimal("0.60")
INTEGRITY_A = Decimal("10")


def credit_integrity_score(grade: str | None) -> Decimal:
    normalized = (grade or "").strip().upper()
    return INTEGRITY_A if normalized in {"A", "AA", "AAA"} else Decimal("0")


def terminal_type_from_purchase_quantity(value: Decimal | None) -> tuple[str | None, str | None]:
    if value is None:
        return None, "购进量为空"
    if value < 0:
        return None, "购进量小于0"
    if value == 0:
        return "普通终端", None
    return "规模终端", None


def calculate_record(scoring: ScoringRow, base: CustomerBaseRow | None) -> CalculatedRecord:
    messages: list[str] = []
    status = "SUCCESS"
    if base is None:
        status = "WARNING"
        messages.append("未找到对应客户基础信息")
    elif (base.customer_name or "").strip() != (scoring.customer_name or "").strip():
        status = "WARNING"
        messages.append("客户名称不一致")

    terminal_type, terminal_error = terminal_type_from_purchase_quantity(scoring.purchase_quantity)
    if terminal_error:
        status = "FAILED"
        messages.append(terminal_error)

    score_fields = [
        ("购进量指标得分", scoring.purchase_quantity_score),
        ("国产中高端雪茄烟购进金额指标得分", scoring.domestic_mid_high_amount_score),
        ("经营规格数指标得分", scoring.operating_specification_score),
        ("购进金额指标得分", scoring.purchase_amount_score),
    ]
    missing = [name for name, value in score_fields if value is None]
    if missing:
        status = "FAILED"
        messages.append("指标得分错误: " + ",".join(missing))

    integrity = credit_integrity_score(base.credit_grade if base else None)
    if status == "FAILED":
        return CalculatedRecord(
            scoring,
            base.customer_name if base else None,
            base.credit_grade if base else None,
            integrity,
            None,
            None,
            None,
            terminal_type,
            status,
            "；".join(messages),
        )
    total = sum((value for _, value in score_fields if value is not None), Decimal("0"))
    weighted = total * BUSINESS_WEIGHT
    final = weighted + integrity
    return CalculatedRecord(
        scoring,
        base.customer_name if base else None,
        base.credit_grade if base else None,
        integrity,
        total,
        weighted,
        final,
        terminal_type,
        status,
        "；".join(messages),
    )
