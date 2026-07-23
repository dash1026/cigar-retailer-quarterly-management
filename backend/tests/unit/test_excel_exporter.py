from openpyxl import load_workbook

from app.domain.importer.excel_exporter import export_rows_to_xlsx, export_rows_to_xlsx_mapped


def test_export_escapes_excel_formula_injection():
    path = export_rows_to_xlsx(
        ["customer_code", "customer_name"],
        [{"customer_code": "001", "customer_name": '=HYPERLINK("x")'}],
        "test_export_",
    )
    wb = load_workbook(path)
    ws = wb.active
    assert ws["A2"].value == "001"
    assert ws["A2"].number_format == "@"
    assert ws["B2"].value.startswith("'=")


def test_mapped_export_keeps_duplicate_business_headers():
    path = export_rows_to_xlsx_mapped(
        [("购进量", "quantity"), ("指标得分", "quantity_score"), ("指标得分", "amount_score")],
        [{"quantity": "193", "quantity_score": "5", "amount_score": "10"}],
        "test_mapped_export_",
    )
    wb = load_workbook(path)
    ws = wb.active
    assert [cell.value for cell in ws[1]] == ["购进量", "指标得分", "指标得分"]
    assert [cell.value for cell in ws[2]] == ["193", "5", "10"]


def test_mapped_export_applies_final_score_number_format():
    path = export_rows_to_xlsx_mapped(
        [("最终得分", "finalScore")],
        [{"finalScore": 39.433}],
        "test_score_format_",
        number_formats={"finalScore": "0.000"},
    )
    wb = load_workbook(path)
    ws = wb.active
    assert ws["A2"].value == 39.433
    assert ws["A2"].number_format == "0.000"
