"""Turn uploaded files into plain text for the model."""

from __future__ import annotations

import io

from pypdf import PdfReader

SUPPORTED_TYPES = {"application/pdf", "text/plain"}
MAX_CHARS = 50_000


class UnsupportedFileError(ValueError):
    pass


class EmptyDocumentError(ValueError):
    pass


def pdf_to_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages)


def file_to_text(data: bytes, content_type: str | None, filename: str | None = None) -> str:
    """Return the text of a PDF or plain-text upload, trimmed to MAX_CHARS."""
    name = (filename or "").lower()
    if content_type == "application/pdf" or name.endswith(".pdf"):
        text = pdf_to_text(data)
    elif content_type == "text/plain" or name.endswith(".txt"):
        text = data.decode("utf-8", errors="replace")
    else:
        raise UnsupportedFileError(f"Unsupported file type: {content_type or name or 'unknown'}")

    text = text.strip()
    if not text:
        raise EmptyDocumentError(
            "No text found in the document. Scanned PDFs need OCR before extraction."
        )
    return text[:MAX_CHARS]
