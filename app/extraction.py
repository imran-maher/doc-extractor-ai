"""The PydanticAI agent that reads document text and returns an ExtractedDocument."""

from __future__ import annotations

from pydantic_ai import Agent
from pydantic_ai.exceptions import UnexpectedModelBehavior

from app.config import settings
from app.schemas import ExtractedDocument, ExtractionResponse
from app.validation import find_missing_text, validate_document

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


class ExtractionFailedError(Exception):
    """The model did not return data matching the schema, even after retries."""


async def extract_document(text: str) -> ExtractionResponse:
    try:
        result = await extraction_agent.run(f"Document text:\n\n{text}")
    except UnexpectedModelBehavior as exc:
        raise ExtractionFailedError(
            "The model could not return valid data for this document. Try again or enter it by hand."
        ) from exc
    document = result.output
    issues = validate_document(document) + find_missing_text(document, text)
    return ExtractionResponse(data=document, issues=issues, is_consistent=not issues)
