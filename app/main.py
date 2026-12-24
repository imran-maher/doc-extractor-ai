"""FastAPI application exposing the extraction endpoints."""

from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from app.config import settings
from app.extraction import ExtractionFailedError, extract_document
from app.schemas import ExtractionResponse, TextExtractionRequest
from app.text import EmptyDocumentError, UnsupportedFileError, file_to_text

app = FastAPI(
    title="Doc Extractor AI",
    description="Turn invoices and receipts into validated, structured JSON with an LLM.",
    version="0.1.0",
)


@app.exception_handler(ExtractionFailedError)
async def extraction_failed(request: Request, exc: ExtractionFailedError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "model": settings.model}


@app.post("/extract/text", response_model=ExtractionResponse)
async def extract_from_text(request: TextExtractionRequest) -> ExtractionResponse:
    return await extract_document(request.text)


@app.post("/extract/file", response_model=ExtractionResponse)
async def extract_from_file(file: UploadFile = File(...)) -> ExtractionResponse:
    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File is too large")
    try:
        text = file_to_text(data, file.content_type, file.filename)
    except UnsupportedFileError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except EmptyDocumentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return await extract_document(text)
