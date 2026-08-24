# app/pipeline.py
import uuid
from datetime import datetime, timezone
from typing import Any
from app.audit.audit_logger import log_assessment_audit
from app.llm.reasoning import build_reasoning
from app.rules_engine.registry import run_applicable_rules, ALL_RULES
from app.schemas.clinical_data import ExtractedRecord
from utils.logger import get_logger

logger = get_logger(__name__)


def run_assessment(extracted_record: ExtractedRecord) -> dict[str, Any]:
    """
    Run full clinical assessment pipeline:
    1. Execute rules engine over ExtractedRecord
    2. Build Gemini/LLM reasoning with RAG retrieval and schema validation
    3. Save immutable audit trail snapshot
    4. Return validated JSON response payload
    """
    assessment_id = f"asm_{uuid.uuid4().hex[:10]}"
    logger.info(f"Running clinical assessment {assessment_id} for doc {extracted_record.source_document_id}")

    # 1. Run applicable clinical rules
    rule_results = run_applicable_rules(extracted_record)

    # 2. Build Gemini LLM reasoning
    reasoning = build_reasoning(rule_results, extracted_record)

    # 3. Log Audit Trail Snapshot
    rule_versions = {r.name: r.version for r in ALL_RULES}
    rule_results_dict = [r.model_dump() for r in rule_results]
    reasoning_dict = reasoning.model_dump()

    log_assessment_audit(
        assessment_id=assessment_id,
        extracted_record=extracted_record.model_dump(),
        rule_results=rule_results_dict,
        rule_versions=rule_versions,
        retrieved_chunk_ids=reasoning.guideline_citations,
        raw_llm_output="",
        validated_output=reasoning_dict,
    )

    return {
        "assessment_id": assessment_id,
        "source_document_id": extracted_record.source_document_id,
        "patient_ref": extracted_record.patient_ref,
        "rule_results": rule_results_dict,
        "reasoning": reasoning_dict,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
