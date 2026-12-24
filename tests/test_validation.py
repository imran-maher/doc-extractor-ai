from datetime import date
from decimal import Decimal

from app.schemas import DocumentType, ExtractedDocument, LineItem
from app.validation import find_missing_text, validate_document


def make_doc(**overrides) -> ExtractedDocument:
    base = dict(
        document_type=DocumentType.invoice,
        vendor_name="Acme Supplies",
        currency="USD",
        line_items=[
            LineItem(description="Widget", quantity=Decimal("2"), unit_price=Decimal("10.00"), amount=Decimal("20.00")),
            LineItem(description="Gadget", quantity=Decimal("1"), unit_price=Decimal("5.50"), amount=Decimal("5.50")),
        ],
        subtotal=Decimal("25.50"),
        tax=Decimal("2.55"),
        total=Decimal("28.05"),
    )
    base.update(overrides)
    return ExtractedDocument(**base)


def test_consistent_document_has_no_issues():
    assert validate_document(make_doc()) == []


def test_line_item_math_mismatch():
    doc = make_doc(
        line_items=[LineItem(description="Widget", quantity=Decimal("3"), unit_price=Decimal("10"), amount=Decimal("20"))],
        subtotal=Decimal("20"),
        tax=None,
        total=Decimal("20"),
    )
    fields = [issue.field for issue in validate_document(doc)]
    assert fields == ["line_items[0].amount"]


def test_line_items_do_not_match_subtotal():
    issues = validate_document(make_doc(subtotal=Decimal("30.00"), total=Decimal("32.55")))
    assert [i.field for i in issues] == ["subtotal"]


def test_total_does_not_match_subtotal_plus_tax():
    issues = validate_document(make_doc(total=Decimal("99.99")))
    assert [i.field for i in issues] == ["total"]


def test_receipt_without_subtotal_compares_items_to_total():
    doc = make_doc(subtotal=None, tax=None, total=Decimal("30.00"))
    assert [i.field for i in validate_document(doc)] == ["total"]


def test_small_rounding_differences_are_tolerated():
    assert validate_document(make_doc(total=Decimal("28.06"))) == []


def test_due_date_before_issue_date():
    doc = make_doc(issue_date=date(2026, 3, 10), due_date=date(2026, 3, 1))
    assert [i.field for i in validate_document(doc)] == ["due_date"]


def test_lowercase_currency_is_flagged():
    assert [i.field for i in validate_document(make_doc(currency="usd"))] == ["currency"]


SOURCE = """ACME   SUPPLIES
Invoice INV-001
Bill To: Northwind Traders
Widget  2
Gadget  1"""


def test_text_found_despite_case_and_spacing():
    assert find_missing_text(make_doc(document_number="INV-001"), SOURCE) == []


def test_changed_text_is_reported():
    doc = make_doc(vendor_name="Acme Holdings", document_number="INV-007")
    assert [i.field for i in find_missing_text(doc, SOURCE)] == ["vendor_name", "document_number"]


def test_empty_text_fields_are_not_reported():
    assert find_missing_text(make_doc(vendor_name=None), SOURCE) == []


def test_name_from_another_field_is_not_caught():
    """Known limit: the customer's name is on the page, so it passes."""
    assert find_missing_text(make_doc(vendor_name="Northwind Traders"), SOURCE) == []
