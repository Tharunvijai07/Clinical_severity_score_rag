# app/llm/schema.py
import json
from typing import Literal
from pydantic import BaseModel, Field, ValidationError
from utils.logger import get_logger

logger = get_logger(__name__)


class LLMOutputError(Exception):
    """Raised when LLM output cannot be parsed or fails Pydantic schema validation."""
    pass


class ReasoningOutput(BaseModel):
    clinical_narrative: str = Field(description="Plain clinical narrative explaining the risk band and findings")
    missing_data_flagged: list[str] = Field(default_factory=list, description="Missing clinical variables that impacted scoring confidence")
    risk_explanation: str = Field(description="Explanation of specific parameters driving the severity/risk score")
    guideline_citations: list[str] = Field(default_factory=list, description="Citations to retrieved clinical guidelines supporting claims")
    confidence: Literal["high", "medium", "low"] = Field(default="medium", description="Model self-assessed confidence")
    requires_clinician_review: bool = Field(default=True, description="Flag indicating if clinician review is required")


def validate_and_parse(raw_json: str) -> ReasoningOutput:
    """
    Parse and validate raw JSON string from LLM output into ReasoningOutput schema.

    Raises
    ------
    LLMOutputError
        If JSON is invalid or fails schema validation.
    """
    if not raw_json or not raw_json.strip():
        raise LLMOutputError("Empty LLM response received.")

    # Strip markdown codeblock fences if present (e.g. ```json ... ```)
    cleaned = raw_json.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        data = json.loads(cleaned)
        return ReasoningOutput(**data)
    except (json.JSONDecodeError, ValidationError) as e:
        logger.warning(f"Validation failed for LLM output: {e}")
        raise LLMOutputError(f"Failed to validate LLM output schema: {e}") from e
