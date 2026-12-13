# app/llm/safety.py
"""
Server-side checks applied to validated LLM reasoning. The LLM only explains; these
decisions are not left to it.
"""
from typing import Any
from app.llm.schema import ReasoningOutput
from app.rules_engine.base import RuleResult
from utils.logger import get_logger

logger = get_logger(__name__)


def _normalize(value: str) -> str:
    return "".join(ch for ch in value.lower() if ch.isalnum())


def split_citations(
    citations: list[str],
    chunks: list[dict[str, Any]],
) -> tuple[list[str], list[str]]:
    """
    Split LLM citations into those that refer to a retrieved chunk (by chunk_id or source
    name) and those that do not match anything retrieved (possibly hallucinated).
    """
    ids = {_normalize(str(c.get("chunk_id") or "")) for c in chunks} - {""}
    sources = {_normalize(str(c.get("source") or "")) for c in chunks} - {"", "unknown"}

    verified: list[str] = []
    unverified: list[str] = []
    for citation in citations:
        norm = _normalize(citation)
        matches = bool(norm) and (
            any(i in norm or norm in i for i in ids)
            or any(s in norm or norm in s for s in sources)
        )
        (verified if matches else unverified).append(citation)
    if unverified:
        logger.warning(f"LLM cited sources that were not retrieved: {unverified}")
    return verified, unverified


def requires_review(reasoning: ReasoningOutput, rule_results: list[RuleResult], unverified_citations: list[str]) -> bool:
    """
    Clinician review may be waived only when every applicable score is a determinate
    low band, nothing is missing, the model is highly confident and every citation is
    grounded. Anything else forces review regardless of what the LLM returned.
    """
    if reasoning.requires_clinician_review:
        return True
    if not rule_results:
        return True
    if reasoning.confidence != "high" or reasoning.missing_data_flagged or unverified_citations:
        return True
    for r in rule_results:
        if r.applicable and (r.risk_band != "low" or r.missing_inputs):
            return True
    return False


def apply_safety_checks(
    reasoning: ReasoningOutput,
    rule_results: list[RuleResult],
    chunks: list[dict[str, Any]],
) -> tuple[ReasoningOutput, list[str]]:
    """Return a corrected copy of the reasoning and the list of unverified citations."""
    verified, unverified = split_citations(reasoning.guideline_citations, chunks)
    review = requires_review(reasoning, rule_results, unverified)
    if review and not reasoning.requires_clinician_review:
        logger.info("Overriding LLM requires_clinician_review=False: safety conditions not met.")
    corrected = reasoning.model_copy(
        update={"guideline_citations": verified, "requires_clinician_review": review}
    )
    return corrected, unverified
