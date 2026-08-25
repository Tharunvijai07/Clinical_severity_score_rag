"""
llm/severity_analyzer.py
─────────────────────────
Orchestrates the full LLM-side analysis:
  1. Computes rule-based clinical scores (NEWS2, qSOFA, CURB-65, Child-Pugh) & entity extraction
  2. Builds prompt with patient text + context + soft anchors
  3. Calls OpenRouter
  4. Parses and validates response into SeverityResult dataclass
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from llm.clinical_rules import evaluate_clinical_anchors
from llm.gemini_client import OpenRouterClient
from llm.prompts import SYSTEM_PROMPT, build_severity_prompt
from rag.retriever import RetrievedChunk
from utils.logger import get_logger

logger = get_logger(__name__)

_VALID_LEVELS = {"Low", "Moderate", "High"}


@dataclass
class SeverityResult:
    """Parsed clinical severity assessment returned by the LLM."""

    severity_score: int
    severity_level: str
    confidence: float
    key_findings: list[str]
    missing_data: list[str]
    risk_explanation: str
    evidence: list[str]
    summary: str
    clinical_scores: dict[str, Any] = field(default_factory=dict)
    extracted_entities: dict[str, list[str]] = field(default_factory=dict)
    raw_response: str = field(default="", repr=False)
    parse_error: str = field(default="", repr=False)

    @property
    def is_valid(self) -> bool:
        return not bool(self.parse_error)

    @property
    def color(self) -> str:
        """Map severity level to a display colour."""
        return {
            "Low":      "#22c55e",   # green
            "Moderate": "#eab308",   # amber
            "High":     "#ef4444",   # red / orange
        }.get(self.severity_level, "#94a3b8")

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity_score": self.severity_score,
            "severity_level": self.severity_level,
            "confidence":     self.confidence,
            "key_findings":   self.key_findings,
            "missing_data":   self.missing_data,
            "risk_explanation": self.risk_explanation,
            "evidence":       self.evidence,
            "summary":        self.summary,
            "clinical_scores": self.clinical_scores,
            "extracted_entities": self.extracted_entities,
        }


def _extract_json(text: str) -> str:
    """Isolate JSON object from model response, handling markdown fences."""
    text = re.sub(r"```(?:json)?\s*", "", text).strip()
    text = text.rstrip("`").strip()
    start = text.find("{")
    end   = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


class SeverityAnalyzer:
    """End-to-end severity analysis orchestrator."""

    def __init__(self, openrouter_client: OpenRouterClient | None = None) -> None:
        self._client = openrouter_client or OpenRouterClient()

    def analyze(
        self,
        patient_text: str,
        context_chunks: list[RetrievedChunk] | None = None,
    ) -> SeverityResult:
        context_chunks = context_chunks or []
        anchors = evaluate_clinical_anchors(patient_text)

        total_entities = sum(len(v) for v in anchors.extracted_entities.values())
        has_clinical_data = (total_entities > 0) or (len(anchors.clinical_scores) > 0)

        anchor_block = anchors.to_prompt_block()
        if not has_clinical_data:
            anchor_block += "\n- WARNING: 0 clinical entities (vitals, labs, diagnoses, symptoms, medications) were detected in this document. If this is an irrelevant non-clinical document, assign severity_score=0."
        else:
            anchor_block += f"\n- CONFIRMED: Valid clinical entities ({total_entities}) and/or clinical scores ({len(anchors.clinical_scores)}) were detected in this report."

        logger.info(
            f"Starting severity analysis — "
            f"patient_text={len(patient_text):,} chars, "
            f"context_chunks={len(context_chunks)}, "
            f"total_entities={total_entities}, "
            f"has_clinical_data={has_clinical_data}, "
            f"anchor={anchors.level} ({anchors.score}/10)"
        )

        # 1. Build prompt
        prompt = build_severity_prompt(
            patient_text,
            context_chunks,
            clinical_anchors=anchor_block,
        )

        # 2. Call OpenRouter
        try:
            raw = self._client.generate(
                prompt=prompt,
                system_instruction=SYSTEM_PROMPT,
            )
        except RuntimeError as exc:
            logger.error(f"OpenRouter call failed: {exc}")
            return self._error_result(str(exc), raw_response="", anchors=anchors)

        # 3. Parse JSON & attach clinical scores / entities
        result = self._parse_response(raw)
        result.clinical_scores = anchors.clinical_scores
        result.extracted_entities = anchors.extracted_entities

        # Post-process safeguards:
        if has_clinical_data:
            # If document HAS clinical data (vitals, labs, calculators), it CANNOT be an irrelevant doc!
            # Ensure severity score is at least the rule-based anchor score if calculated scores exist
            if anchors.score > result.severity_score:
                result.severity_score = anchors.score
                result.severity_level = anchors.level

            # If LLM erroneously mentioned "irrelevant document" for a report with clinical data, clean up summary/findings
            if "irrelevant" in result.summary.lower() or "non-clinical" in result.summary.lower():
                result.summary = f"Patient clinical report evaluated with rule baseline severity {anchors.level} (Score {anchors.score}/10). Key clinical findings and parameters were detected and synthesized."
            result.key_findings = [f for f in result.key_findings if "irrelevant document" not in f.lower()]
            if not result.key_findings and anchors.findings:
                result.key_findings = [f.split(" (+")[0] for f in anchors.findings]
        else:
            # If NO clinical data exists and flagged as irrelevant document, clear missing_data alerts
            is_irrelevant = (
                "irrelevant" in result.summary.lower()
                or "non-clinical" in result.summary.lower()
                or "irrelevant" in result.risk_explanation.lower()
                or any("irrelevant" in k.lower() for k in result.key_findings)
            )
            if is_irrelevant:
                result.missing_data = []

        return result

    # ── Parsing helpers ────────────────────────────────────────────────────────

    def _parse_response(self, raw: str) -> SeverityResult:
        try:
            json_str = _extract_json(raw)
            data: dict[str, Any] = json.loads(json_str)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.error(f"JSON parse error: {exc}\nRaw:\n{raw[:500]}")
            return self._error_result(
                f"Could not parse model response as JSON: {exc}",
                raw_response=raw,
            )

        errors: list[str] = []

        score = data.get("severity_score")
        if not isinstance(score, (int, float)):
            errors.append(f"severity_score must be numeric, got: {type(score)}")
            score = 0
        score = max(0, min(10, int(score)))

        level = data.get("severity_level", "")
        if level not in _VALID_LEVELS:
            logger.warning(f"Invalid severity_level '{level}', inferring from score.")
            level = self._score_to_level(score)

        confidence = data.get("confidence", 0.0)
        if not isinstance(confidence, (int, float)):
            errors.append(f"confidence must be numeric, got: {type(confidence)}")
            confidence = 0.0
        confidence = max(0.0, min(1.0, float(confidence)))

        findings = data.get("key_findings", [])
        if not isinstance(findings, list):
            findings = [str(findings)]

        missing_data = data.get("missing_data", [])
        if not isinstance(missing_data, list):
            missing_data = [str(missing_data)]

        risk_explanation = str(data.get("risk_explanation", "No detailed risk explanation provided."))

        evidence = data.get("evidence", [])
        if not isinstance(evidence, list):
            evidence = [str(evidence)]

        summary = str(data.get("summary", "No summary provided."))

        if errors:
            logger.warning(f"Validation issues: {errors}")

        return SeverityResult(
            severity_score=score,
            severity_level=level,
            confidence=confidence,
            key_findings=[str(f) for f in findings],
            missing_data=[str(m) for m in missing_data],
            risk_explanation=risk_explanation,
            evidence=[str(e) for e in evidence],
            summary=summary,
            raw_response=raw,
            parse_error="; ".join(errors),
        )

    @staticmethod
    def _score_to_level(score: int) -> str:
        if score <= 3:
            return "Low"
        elif score <= 6:
            return "Moderate"
        return "High"

    @staticmethod
    def _error_result(error_msg: str, raw_response: str, anchors: Any = None) -> SeverityResult:
        return SeverityResult(
            severity_score=0,
            severity_level="Low",
            confidence=0.0,
            key_findings=["Analysis failed — see error details."],
            missing_data=[],
            risk_explanation="Analysis encountered an error.",
            evidence=[],
            summary=f"Error during analysis: {error_msg}",
            clinical_scores=anchors.clinical_scores if anchors else {},
            extracted_entities=anchors.extracted_entities if anchors else {},
            raw_response=raw_response,
            parse_error=error_msg,
        )
