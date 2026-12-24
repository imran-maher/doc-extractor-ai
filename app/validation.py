"""Deterministic checks run on the model's output.

LLMs can misread numbers, so every extraction is cross-checked:
line items should add up to the subtotal, and subtotal + tax should equal the total.
Names and numbers copied as text should also appear in the document itself.
"""

from __future__ import annotations

from decimal import Decimal

from app.schemas import ExtractedDocument, ValidationIssue

# Allow for rounding on printed documents (e.g. per-line tax rounding).
TOLERANCE = Decimal("0.02")


def _close(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= TOLERANCE


def validate_document(doc: ExtractedDocument) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    for i, item in enumerate(doc.line_items):
        if item.unit_price is not None:
            expected = item.quantity * item.unit_price
            if not _close(expected, item.amount):
                issues.append(
                    ValidationIssue(
                        field=f"line_items[{i}].amount",
                        message=f"quantity x unit_price = {expected}, but amount is {item.amount}",
                    )
                )

    if doc.line_items:
        items_sum = sum((item.amount for item in doc.line_items), Decimal("0"))
        reference = doc.subtotal if doc.subtotal is not None else None
        if reference is None and doc.tax is None and doc.total is not None:
            reference = doc.total
        if reference is not None and not _close(items_sum, reference):
            field = "subtotal" if doc.subtotal is not None else "total"
            issues.append(
                ValidationIssue(
                    field=field,
                    message=f"line items add up to {items_sum}, but {field} is {reference}",
                )
            )

    if doc.subtotal is not None and doc.total is not None:
        expected_total = doc.subtotal + (doc.tax or Decimal("0"))
        if not _close(expected_total, doc.total):
            issues.append(
                ValidationIssue(
                    field="total",
                    message=f"subtotal + tax = {expected_total}, but total is {doc.total}",
                )
            )

    if doc.issue_date and doc.due_date and doc.due_date < doc.issue_date:
        issues.append(ValidationIssue(field="due_date", message="due date is before the issue date"))

    if doc.currency is not None and not doc.currency.isupper():
        issues.append(ValidationIssue(field="currency", message="currency should be an ISO 4217 code"))

    return issues


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())


def find_missing_text(doc: ExtractedDocument, source: str) -> list[ValidationIssue]:
    """Report text values that do not appear in the source document.

    This catches invented or changed names. It cannot catch a value that is on the
    page but belongs to another field, such as the customer's name used as the vendor.
    """
    values = [("vendor_name", doc.vendor_name), ("document_number", doc.document_number)]
    values += [(f"line_items[{i}].description", item.description) for i, item in enumerate(doc.line_items)]

    text = _normalize(source)
    return [
        ValidationIssue(field=field, message=f'"{value}" does not appear in the document')
        for field, value in values
        if value and _normalize(value) not in text
    ]
