# app/pipeline.py
import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any
from app.audit.audit_logger import log_assessment_audit
from app.llm.reasoning import build_reasoning_with_raw, retrieve_guidance_for_assessment
from app.llm.safety import apply_safety_checks
from app.rules_engine.registry import run_applicable_rules, ALL_RULES
from app.schemas.clinical_data import ExtractedRecord
from utils.logger import get_logger

logger = get_logger(__name__)


def _chunk_id(chunk: dict[str, Any]) -> str:
    """The stored chunk id, or a content hash when the store did not return one."""
    return chunk.get("chunk_id") or "sha256:" + hashlib.sha256(chunk.get("text", "").encode("utf-8")).hexdigest()[:32]


def run_assessment(extracted_record: ExtractedRecord) -> dict[str, Any]:
    """
    Run full clinical assessment pipeline:
    1. Execute rules engine over ExtractedRecord
    2. Retrieve guideline chunks
    3. Build LLM reasoning with schema validation, then apply server-side safety checks
    4. Save audit trail snapshot (the request fails if it cannot be saved)
    5. Return validated JSON response payload
    """
    assessment_id = f"asm_{uuid.uuid4().hex[:10]}"
    logger.info(f"Running clinical assessment {assessment_id} for doc {extracted_record.source_document_id}")

    # 1. Run applicable clinical rules
    rule_results = run_applicable_rules(extracted_record)

    # 2. Retrieve guideline chunks (returned to the client so the UI can show its evidence)
    retrieved_chunks = retrieve_guidance_for_assessment(rule_results, extracted_record)

    # 3. LLM reasoning. The LLM only explains; rule_results are never modified.
    reasoning, raw_llm_output = build_reasoning_with_raw(rule_results, extracted_record, chunks=retrieved_chunks)
    reasoning, unverified_citations = apply_safety_checks(reasoning, rule_results, retrieved_chunks)

    # 4. Audit trail snapshot
    rule_versions = {r.name: r.version for r in ALL_RULES}
    rule_results_dict = [r.model_dump(mode="json") for r in rule_results]
    reasoning_dict = reasoning.model_dump(mode="json")

    log_assessment_audit(
        assessment_id=assessment_id,
        extracted_record=extracted_record.model_dump(mode="json"),
        rule_results=rule_results_dict,
        rule_versions=rule_versions,
        retrieved_chunk_ids=[_chunk_id(c) for c in retrieved_chunks],
        raw_llm_output=raw_llm_output,
        validated_output={**reasoning_dict, "unverified_citations": unverified_citations},
    )

    return {
        "assessment_id": assessment_id,
        "source_document_id": extracted_record.source_document_id,
        "patient_ref": extracted_record.patient_ref,
        "rule_results": rule_results_dict,
        "reasoning": reasoning_dict,
        "unverified_citations": unverified_citations,
        "retrieved_chunks": retrieved_chunks,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
