"""The PydanticAI agent that reads document text and returns an ExtractedDocument."""

from __future__ import annotations

from pydantic_ai import Agent

from app.config import settings
from app.schemas import ExtractedDocument, ExtractionResponse
from app.validation import validate_document

SYSTEM_PROMPT = """\
You extract structured data from invoices and receipts.

Rules:
- Copy values exactly as printed. Never invent or estimate a value; use null if it is missing.
- Amounts are plain numbers without currency symbols or thousands separators.
- Use ISO 4217 currency codes (USD, EUR, GBP, PKR, ...). Infer from symbols only when unambiguous.
- Dates use YYYY-MM-DD.
- One line item per billed row. Do not include subtotal, tax or total rows as line items.
- If the text is not an invoice or receipt, set document_type to "other" and leave other fields empty.
"""

# defer_model_check lets the app start (and tests run) without provider API keys;
# the key is only needed when a real model is called.
extraction_agent = Agent(
    settings.model,
    output_type=ExtractedDocument,
    system_prompt=SYSTEM_PROMPT,
    retries=2,
    defer_model_check=True,
)


async def extract_document(text: str) -> ExtractionResponse:
    result = await extraction_agent.run(f"Document text:\n\n{text}")
    document = result.output
    issues = validate_document(document)
    return ExtractionResponse(data=document, issues=issues, is_consistent=not issues)
