"""API tests. The LLM is replaced with PydanticAI's TestModel, so no API key is needed."""

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.models.test import TestModel

from app.extraction import extraction_agent
from app.main import app

client = TestClient(app)

GOOD_OUTPUT = {
    "document_type": "invoice",
    "vendor_name": "Acme Supplies",
    "document_number": "INV-001",
    "issue_date": "2026-03-01",
    "due_date": "2026-03-31",
    "currency": "USD",
    "line_items": [
        {"description": "Widget", "quantity": "2", "unit_price": "10.00", "amount": "20.00"},
        {"description": "Gadget", "quantity": "1", "unit_price": "5.50", "amount": "5.50"},
    ],
    "subtotal": "25.50",
    "tax": "2.55",
    "total": "28.05",
}


@pytest.fixture
def model_returns():
    """Make the agent return a fixed output for the duration of a test."""

    def _set(output: dict):
        return extraction_agent.override(model=TestModel(custom_output_args=output))

    return _set


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_extract_text_returns_structured_data(model_returns):
    with model_returns(GOOD_OUTPUT):
        response = client.post("/extract/text", json={"text": "INVOICE INV-001 ..."})
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["vendor_name"] == "Acme Supplies"
    assert len(body["data"]["line_items"]) == 2
    assert body["is_consistent"] is True
    assert body["issues"] == []


def test_inconsistent_totals_are_reported(model_returns):
    with model_returns({**GOOD_OUTPUT, "total": "99.99"}):
        response = client.post("/extract/text", json={"text": "INVOICE INV-001 ..."})
    body = response.json()
    assert body["is_consistent"] is False
    assert [issue["field"] for issue in body["issues"]] == ["total"]


def test_extract_file_txt(model_returns):
    with model_returns(GOOD_OUTPUT):
        response = client.post(
            "/extract/file", files={"file": ("invoice.txt", b"INVOICE INV-001", "text/plain")}
        )
    assert response.status_code == 200
    assert response.json()["data"]["document_number"] == "INV-001"


def test_unsupported_file_type():
    response = client.post("/extract/file", files={"file": ("scan.png", b"\x89PNG", "image/png")})
    assert response.status_code == 415


def test_empty_text_is_rejected():
    response = client.post("/extract/text", json={"text": ""})
    assert response.status_code == 422
