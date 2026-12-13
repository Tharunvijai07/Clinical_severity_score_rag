# app/api/routes_assessment.py
from typing import Optional
from fastapi import APIRouter, HTTPException, Body, File, UploadFile
from pydantic import BaseModel, Field
from app.extraction.extractor import extract_record_from_text
from app.llm.schema import LLMOutputError
from app.pipeline import run_assessment
from app.schemas.clinical_data import ExtractedRecord
from rag.pdf_parser import extract_text_from_pdf
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["Assessment"])


class TextAssessmentRequest(BaseModel):
    patient_text: str = Field(..., description="Raw or de-identified clinical findings/lab text")
    document_id: str = Field(default="doc_custom", description="Optional document ID reference")


@router.post("/assessment")
def create_assessment_from_record(
    record: ExtractedRecord = Body(..., description="Structured extracted clinical record")
) -> dict:
    """
    Execute Clinical Rules Engine + LLM Reasoning Layer for a structured ExtractedRecord payload.
    """
    try:
        result = run_assessment(record)
        return result
    except LLMOutputError as exc:
        logger.error(f"Reasoning validation failed: {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Reasoning generation failed validation: {exc}"
        ) from exc
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to execute clinical assessment: {exc}"
        ) from exc


@router.post("/assessment/text")
def create_assessment_from_text(
    request: TextAssessmentRequest = Body(...)
) -> dict:
    """
    Extract clinical parameters from raw text and run full rules engine + reasoning assessment.
    """
    if not request.patient_text.strip():
        raise HTTPException(status_code=400, detail="Patient clinical text cannot be empty.")

    try:
        record = extract_record_from_text(request.patient_text, document_id=request.document_id)
        result = run_assessment(record)
        result["extracted_text"] = request.patient_text
        return result
    except LLMOutputError as exc:
        logger.error(f"Reasoning validation failed: {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Reasoning generation failed validation: {exc}"
        ) from exc
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=500,
            detail=f"Assessment from text failed: {exc}"
        ) from exc


@router.post("/assessment/upload")
async def create_assessment_from_pdf(file: UploadFile = File(...)) -> dict:
    """
    Upload a PDF report, extract its text and run the full rules engine + reasoning assessment.

    This is the PDF entry point the React UI uses. Severity scores come from the
    rules engine; the LLM only writes the explanation.
    """
    filename = file.filename or "report.pdf"
    if file.content_type != "application/pdf" and not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF report.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")

    try:
        extracted_text = extract_text_from_pdf(pdf_bytes)
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from the PDF. Check that it is a readable lab report PDF.",
        ) from exc

    if not extracted_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No clinical text was found in the PDF after extraction.",
        )

    try:
        record = extract_record_from_text(extracted_text, document_id=filename)
        result = run_assessment(record)
        result["extracted_text"] = extracted_text
        return result
    except LLMOutputError as exc:
        logger.error(f"Reasoning validation failed: {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Reasoning generation failed validation: {exc}"
        ) from exc
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=500,
            detail=f"Assessment from PDF failed: {exc}"
        ) from exc
