"""Pydantic models for extracted documents and API responses."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    invoice = "invoice"
    receipt = "receipt"
    other = "other"


class LineItem(BaseModel):
    description: str = Field(description="What was sold or billed")
    quantity: Decimal = Field(default=Decimal("1"), ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0, description="Price per unit")
    amount: Decimal = Field(ge=0, description="Line total as printed on the document")


class ExtractedDocument(BaseModel):
    """The structured data the model must return for each document."""

    document_type: DocumentType
    vendor_name: str | None = Field(default=None, description="Seller / issuer of the document")
    document_number: str | None = Field(default=None, description="Invoice or receipt number")
    issue_date: date | None = None
    due_date: date | None = None
    currency: str | None = Field(
        default=None, min_length=3, max_length=3, description="ISO 4217 code, e.g. USD, EUR, PKR"
    )
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: Decimal | None = Field(default=None, ge=0)
    tax: Decimal | None = Field(default=None, ge=0)
    total: Decimal | None = Field(default=None, ge=0)


class ValidationIssue(BaseModel):
    field: str
    message: str


class ExtractionResponse(BaseModel):
    data: ExtractedDocument
    issues: list[ValidationIssue] = Field(
        default_factory=list,
        description="Consistency problems found after extraction (empty means the numbers add up)",
    )
    is_consistent: bool


class TextExtractionRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50_000)
