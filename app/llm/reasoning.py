# app/llm/reasoning.py
import json
from typing import Any, Optional
from app.llm.gemini_client import generate_reasoning
from app.llm.prompts import REASONING_PROMPT, RETRY_PROMPT_PREFIX
from app.llm.schema import ReasoningOutput, LLMOutputError, validate_and_parse
from app.rag.retriever import retrieve_relevant_guidance
from app.rules_engine.base import RuleResult
from app.schemas.clinical_data import ExtractedRecord
from utils.logger import get_logger

logger = get_logger(__name__)


def build_retrieval_query(
    rule_results: list[RuleResult],
    extracted_record: ExtractedRecord,
) -> str:
    """Build the guideline retrieval query from rule outputs and key symptoms/diagnoses."""
    query_parts = [f"{r.rule_name} {r.risk_band} risk" for r in rule_results if r.applicable]
    if extracted_record.diagnoses:
        query_parts.extend(extracted_record.diagnoses[:3])
    if extracted_record.symptoms:
        query_parts.extend(extracted_record.symptoms[:3])
    
    return " ".join(query_parts) if query_parts else "clinical severity risk assessment guidelines"


def build_reasoning(
    rule_results: list[RuleResult],
    extracted_record: ExtractedRecord,
    chunks: Optional[list[dict[str, Any]]] = None,
) -> ReasoningOutput:
    """
    Orchestrate guideline retrieval, LLM reasoning generation, and schema validation with retry logic.

    Pass ``chunks`` when the caller has already retrieved guidance (so it can
    return the same chunks to the client). Otherwise they are retrieved here.
    """
    if chunks is None:
        query = build_retrieval_query(rule_results, extracted_record)
        logger.info(f"Building RAG reasoning with query: '{query}'")
        chunks = retrieve_relevant_guidance(query, top_k=5)

    rule_results_json = json.dumps([r.model_dump() for r in rule_results], indent=2)
    retrieved_chunks_json = json.dumps(chunks, indent=2)
    extracted_record_json = extracted_record.model_dump_json(indent=2)
    schema_json = json.dumps(ReasoningOutput.model_json_schema(), indent=2)

    prompt = REASONING_PROMPT.format(
        rule_results_json=rule_results_json,
        retrieved_chunks=retrieved_chunks_json,
        extracted_record_json=extracted_record_json,
        schema_json=schema_json,
    )

    # First generation attempt
    raw = generate_reasoning(prompt)
    try:
        return validate_and_parse(raw)
    except LLMOutputError as exc:
        logger.warning(f"First LLM reasoning attempt failed validation: {exc}. Retrying once with stricter prompt...")
        
        # Single retry with stricter prompt prefix
        retry_prompt = (
            RETRY_PROMPT_PREFIX.format(schema_json=schema_json)
            + prompt
        )
        raw_retry = generate_reasoning(retry_prompt)
        try:
            return validate_and_parse(raw_retry)
        except LLMOutputError as retry_exc:
            logger.error(f"LLM reasoning retry attempt also failed validation: {retry_exc}")
            raise LLMOutputError(f"Reasoning output failed schema validation after retry: {retry_exc}") from retry_exc
