# app/api/routes_assessment.py
from fastapi import APIRouter, HTTPException, Body, File, UploadFile
from pydantic import BaseModel, Field
from app.audit.audit_logger import AuditLogError
from app.extraction.extractor import extract_record_from_text
from rag.pdf_parser import extract_text_from_pdf
from app.llm.schema import LLMOutputError
from app.pipeline import run_assessment
from app.schemas.clinical_data import ExtractedRecord
from utils.config import MAX_UPLOAD_BYTES
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["Assessment"])


class TextAssessmentRequest(BaseModel):
    patient_text: str = Field(..., description="Raw or de-identified clinical findings/lab text")
    document_id: str = Field(default="doc_custom", description="Optional document ID reference")


def _run(record: ExtractedRecord) -> dict:
    """Run the pipeline and map failures to HTTP errors. Details go to the server log, not the client."""
    try:
        return run_assessment(record)
    except LLMOutputError as exc:
        logger.error(f"Reasoning validation failed: {exc}")
        raise HTTPException(
            status_code=502,
            detail="The model's reasoning did not pass schema validation after a retry. Please try again.",
        ) from exc
    except AuditLogError as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=500,
            detail="The assessment could not be saved to the audit trail, so it was not returned.",
        ) from exc
    except RuntimeError as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=502,
            detail="The model request failed. Check the LLM API key, model and account credits.",
        ) from exc
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(status_code=500, detail="Failed to execute clinical assessment.") from exc


@router.post("/assessment")
def create_assessment_from_record(
    record: ExtractedRecord = Body(..., description="Structured extracted clinical record")
) -> dict:
    """
    Execute Clinical Rules Engine + LLM Reasoning Layer for a structured ExtractedRecord payload.
    """
    return _run(record)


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
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(status_code=422, detail="Could not extract clinical values from the text.") from exc

    result = _run(record)
    result["extracted_record"] = record.model_dump(mode="json")
    return result


def read_pdf_upload(file: UploadFile) -> bytes:
    """Validate type and size of an uploaded PDF and return its bytes."""
    filename = (file.filename or "").lower()
    if file.content_type != "application/pdf" and not filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF report.")

    pdf_bytes = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(pdf_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"The PDF is larger than the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.",
        )
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")
    return pdf_bytes


def pdf_to_text(pdf_bytes: bytes) -> str:
    try:
        extracted_text = extract_text_from_pdf(pdf_bytes)
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from the PDF. Check that it is a readable lab report PDF.",
        ) from exc
    if not extracted_text.strip():
        raise HTTPException(status_code=422, detail="No clinical text was found in the PDF after extraction.")
    return extracted_text


@router.post("/assessment/upload")
def create_assessment_from_pdf(file: UploadFile = File(...)) -> dict:
    """
    Extract text from an uploaded PDF report, extract clinical parameters, and run the
    rules engine + reasoning assessment. Sync handler: FastAPI runs it in a threadpool,
    so the blocking LLM call does not stall the event loop.
    """
    extracted_text = pdf_to_text(read_pdf_upload(file))

    try:
        record = extract_record_from_text(extracted_text, document_id=file.filename or "uploaded_pdf")
    except Exception as exc:
        logger.exception(exc)
        raise HTTPException(status_code=422, detail="Could not extract clinical values from the PDF text.") from exc

    result = _run(record)
    result["extracted_text"] = extracted_text
    result["extracted_record"] = record.model_dump(mode="json")
    return result
