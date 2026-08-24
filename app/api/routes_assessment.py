# app/api/routes_assessment.py
from typing import Optional
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from app.extraction.extractor import extract_record_from_text
from app.llm.schema import LLMOutputError
from app.pipeline import run_assessment
from app.schemas.clinical_data import ExtractedRecord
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
