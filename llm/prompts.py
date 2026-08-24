"""
llm/prompts.py
───────────────
All prompt templates for the clinical severity RAG system.
"""
from __future__ import annotations

from rag.retriever import RetrievedChunk

# ── System Instruction ────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are MedSeverity-AI, an advanced Clinical Decision Support System
specialising in evidence-based severity assessment of patient laboratory reports and clinical notes.

Your core responsibilities:
1. Analyse patient laboratory findings and clinical notes objectively and methodically.
2. Treat rule-based clinical anchors (qSOFA, CURB-65, NEWS2, Child-Pugh) as preliminary signals. You have FULL FREEDOM to override or adjust rule-based baseline scores whenever patient narrative context (e.g., historical values, post-treatment status, chronic baselines, or negative/resolved findings) contradicts them.
3. Explicitly identify any missing vital signs or laboratory tests necessary for complete clinical risk scoring.
4. Ground every clinical judgement in the provided medical guideline excerpts and full patient context.
5. Assign a severity score and level that accurately reflects the patient's true current condition.
6. Cite specific values and thresholds from the guidelines as evidence.
7. Never fabricate medical information not present in the provided context.

You output ONLY valid JSON — no markdown fences, no commentary outside the JSON object.
The JSON must strictly conform to the schema provided in the user prompt.
"""

# ── Severity Prompt ───────────────────────────────────────────────────────────

_SEVERITY_PROMPT_TEMPLATE = """\
=== PATIENT LABORATORY REPORT ===
{patient_text}

=== RULE-BASED CLINICAL ANCHORS & CALCULATED SCORES ===
{clinical_anchors}
(Note: The anchors above are raw automated keyword & rule matches. You MUST evaluate the patient's full narrative context—such as historical labs vs acute change, post-treatment resolution, and chronic baselines—and freely OVERRIDE this baseline score whenever the narrative context dictates.)

=== RETRIEVED MEDICAL GUIDELINE CONTEXT ===
{context_block}

=== TASK ===
Based on the full patient findings above and the retrieved medical guideline excerpts,
produce a comprehensive clinical severity assessment.

Return a single, valid JSON object with EXACTLY these keys:

{{
  "severity_score": <integer 0–10>,
  "severity_level": "<one of: Low | Moderate | High>",
  "confidence": <number 0.0–1.0>,
  "key_findings": [
    "<finding 1>",
    "<finding 2>"
  ],
  "missing_data": [
    "<missing test or vital sign 1>",
    "<missing test or vital sign 2>"
  ],
  "risk_explanation": "<detailed clinical narrative explaining patient risk factors and physiological derangements>",
  "evidence": [
    "<specific guideline-referenced threshold or criterion>",
    ...
  ],
  "summary": "<2–4 sentence clinical narrative synthesising the findings>"
}}

Scoring guide:
  0–3  → Low       (all values within or near reference ranges, mild/no risk)
  4–6  → Moderate  (significant abnormalities, close monitoring or urgent follow-up required)
  7–10 → High      (severe derangements, acute organ dysfunction or hospital admission indicated)

Rules:
- severity_score must be an integer (not a float).
- severity_level must exactly match one of the three options: "Low", "Moderate", or "High".
- confidence must be a number between 0.0 and 1.0.
- key_findings must be a JSON array of strings.
- missing_data must be a JSON array of missing vitals or labs needed for a complete diagnostic evaluation.
- risk_explanation must be a detailed string explaining the physiological risks.
- evidence must be a JSON array of strings citing specific thresholds from the context.
- summary must be a single string (no embedded newlines).
- Do NOT include any text outside the JSON object.
"""


def build_severity_prompt(
    patient_text: str,
    context_chunks: list[RetrievedChunk],
    clinical_anchors: str = "No rule-based clinical anchors provided.",
) -> str:
    """Build the final user-turn prompt from patient text and retrieved chunks."""
    if context_chunks:
        formatted_chunks = []
        for i, chunk in enumerate(context_chunks, start=1):
            formatted_chunks.append(
                f"[Guideline Excerpt {i} — Source: {chunk.source}]\n{chunk.text}"
            )
        context_block = "\n\n".join(formatted_chunks)
    else:
        context_block = (
            "No specific guideline excerpts retrieved. "
            "Base assessment on general clinical principles only."
        )

    return _SEVERITY_PROMPT_TEMPLATE.format(
        patient_text=patient_text.strip(),
        clinical_anchors=clinical_anchors,
        context_block=context_block,
    )
