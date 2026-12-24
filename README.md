# Doc Extractor AI

[![tests](https://github.com/imran-maher/doc-extractor-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/imran-maher/doc-extractor-ai/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PydanticAI](https://img.shields.io/badge/PydanticAI-E92063?logo=pydantic&logoColor=white)

A small, production-style API that turns **invoices and receipts** (PDF or plain text) into **validated, structured JSON** using an LLM.

The model output isn't trusted blindly. Every extraction is parsed into a strict Pydantic schema and then cross-checked: line items must add up to the subtotal, and subtotal plus tax must equal the total. Names, document numbers and item descriptions must also appear in the document text. Anything that fails a check is returned as an `issues` list, so a human or downstream system knows exactly what to review.

## How it works

```
 PDF / text ──► text extraction ──► PydanticAI agent ──► ExtractedDocument ──► consistency checks ──► JSON response
                 (pypdf)            (any LLM provider)    (strict schema)       (pure Python)          data + issues
```

1. **Text extraction:** `pypdf` pulls text from PDFs. Plain-text uploads are read directly.
2. **Structured output:** a PydanticAI agent with `output_type=ExtractedDocument` forces the model to return data matching the schema. Invalid output is retried automatically.
3. **Validation:** deterministic checks in `app/validation.py` catch misread numbers, impossible dates and text that is not in the document.

If the model still returns invalid data after two retries, the API answers with status `502` and a clear message.

## Example

```bash
curl -X POST http://localhost:8000/extract/file -F "file=@samples/invoice.txt"
```

```json
{
  "data": {
    "document_type": "invoice",
    "vendor_name": "ACME SUPPLIES LTD",
    "document_number": "INV-2026-0142",
    "issue_date": "2026-03-03",
    "due_date": "2026-04-02",
    "currency": "USD",
    "line_items": [
      { "description": "ESP32 DevKit V1", "quantity": "10", "unit_price": "8.50", "amount": "85.00" },
      { "description": "DS18B20 Temperature Sensor", "quantity": "20", "unit_price": "1.75", "amount": "35.00" },
      { "description": "12V PWM Cooling Fan", "quantity": "4", "unit_price": "12.00", "amount": "48.00" }
    ],
    "subtotal": "168.00",
    "tax": "16.80",
    "total": "184.80"
  },
  "issues": [],
  "is_consistent": true
}
```

If the model misreads a number, for example a total of `148.80`, the response still contains the data, with `"is_consistent": false` and an issue such as `subtotal + tax = 184.80, but total is 148.80`.

## API

| Method | Endpoint | Body | Description |
|---|---|---|---|
| GET | `/health` | | Service status and configured model |
| POST | `/extract/text` | `{"text": "..."}` | Extract from raw text |
| POST | `/extract/file` | multipart `file` (PDF or .txt) | Extract from an uploaded file (max 5 MB) |

Interactive docs are at `/docs` (Swagger UI) once the server is running.

## Getting started

```bash
git clone https://github.com/imran-maher/doc-extractor-ai.git
cd doc-extractor-ai
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env        # add your API key and choose a model
uvicorn app.main:app --reload --env-file .env
```

### Choosing a model

Set `DOC_EXTRACTOR_MODEL` to any [PydanticAI model string](https://ai.pydantic.dev/models/), for example `openai:gpt-4o-mini` (the default), `anthropic:...` or `google-gla:...`. Then install that provider's extra, such as `pip install "pydantic-ai-slim[anthropic]"`, and set its API key.

## Tests

```bash
pytest
```

The API tests replace the LLM with PydanticAI's `TestModel`, so they run offline with no API key. Validation and PDF parsing are covered by plain unit tests. CI runs the suite on Python 3.11–3.13.

## Project structure

```
app/
├── main.py          # FastAPI routes
├── extraction.py    # PydanticAI agent and system prompt
├── schemas.py       # Pydantic models (ExtractedDocument, LineItem, responses)
├── validation.py    # Deterministic consistency checks
├── text.py          # PDF and text file handling
└── config.py        # Environment-based settings
tests/               # Unit and API tests
samples/             # Example documents
```

## Limitations and next steps

- `is_consistent: true` means the checks passed, not that every value is right. For example, the customer's name used as the vendor is not caught.
- Scanned (image-only) PDFs need OCR first. Adding a vision model or Tesseract step is the natural next feature.
- Add persistence (PostgreSQL + SQLAlchemy) to store extractions and review status.
- Add per-field confidence and a review endpoint for flagged documents.

## Author

**Muhammad Imran**: [imranmaher.com](https://imranmaher.com) · [Upwork](https://www.upwork.com/freelancers/~01f8c000c5fa9dc3a2) · [GitHub](https://github.com/imran-maher)
