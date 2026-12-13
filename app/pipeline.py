# app/pipeline.py
import uuid
from datetime import datetime, timezone
from typing import Any
from app.audit.audit_logger import log_assessment_audit
from app.llm.reasoning import build_reasoning, build_retrieval_query
from app.rag.retriever import retrieve_relevant_guidance
from app.rules_engine.registry import run_applicable_rules, ALL_RULES
from app.schemas.clinical_data import ExtractedRecord
from utils.logger import get_logger

logger = get_logger(__name__)


def run_assessment(extracted_record: ExtractedRecord) -> dict[str, Any]:
    """
    Run full clinical assessment pipeline:
    1. Execute rules engine over ExtractedRecord
    2. Retrieve guideline chunks (RAG)
    3. Build Gemini/LLM reasoning over the rule results and chunks, with schema validation
    4. Save immutable audit trail snapshot
    5. Return validated JSON response payload
    """
    assessment_id = f"asm_{uuid.uuid4().hex[:10]}"
    logger.info(f"Running clinical assessment {assessment_id} for doc {extracted_record.source_document_id}")

    # 1. Run applicable clinical rules
    rule_results = run_applicable_rules(extracted_record)

    ran = {r.rule_name for r in rule_results}
    rules_not_applicable = [rule.name for rule in ALL_RULES if rule.name not in ran]

    # 2. Retrieve guideline chunks once, so the same chunks feed the LLM
    #    and are returned to the client for display.
    query = build_retrieval_query(rule_results, extracted_record)
    logger.info(f"Retrieving guideline chunks with query: '{query}'")
    retrieved_chunks = retrieve_relevant_guidance(query, top_k=5)

    # 3. Build LLM reasoning. The LLM explains the rule scores; it does not set them.
    reasoning = build_reasoning(rule_results, extracted_record, chunks=retrieved_chunks)

    # 4. Log Audit Trail Snapshot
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
        "rules_not_applicable": rules_not_applicable,
        "retrieved_chunks": retrieved_chunks,
        "reasoning": reasoning_dict,
        "extracted_record": extracted_record.model_dump(mode="json"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
