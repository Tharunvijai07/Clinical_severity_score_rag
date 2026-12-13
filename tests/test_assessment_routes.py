# tests/test_assessment_routes.py
from unittest.mock import patch

import pymupdf
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes_assessment import router


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def _pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


@patch("app.api.routes_assessment.run_assessment")
def test_upload_pdf_runs_rules_engine(mock_run):
    mock_run.return_value = {"assessment_id": "asm_test", "rule_results": []}
    pdf = _pdf_bytes("Patient 70 yrs old. RR 30, BP 85/50, BUN 28.")

    response = _client().post(
        "/api/assessment/upload",
        files={"file": ("report.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["assessment_id"] == "asm_test"
    assert "RR 30" in body["extracted_text"]

    record = mock_run.call_args.args[0]
    assert record.vitals.respiratory_rate == 30
    assert record.source_document_id == "report.pdf"


def test_upload_rejects_non_pdf():
    response = _client().post(
        "/api/assessment/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400


def test_upload_rejects_empty_pdf():
    response = _client().post(
        "/api/assessment/upload",
        files={"file": ("report.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 400
