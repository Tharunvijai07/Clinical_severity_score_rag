# app/llm/prompts.py

REASONING_PROMPT = """You are assisting a clinician by explaining a computed risk score.
You do NOT compute scores yourself — scores are provided below and must not be altered.

RULE RESULTS:
{rule_results_json}

RETRIEVED GUIDELINE EXCERPTS:
{retrieved_chunks}

PATIENT SUMMARY (de-identified):
{extracted_record_json}

Instructions:
- Explain the risk band in plain clinical language, referencing the specific values that drove it.
- Explicitly list any missing data that limited scoring confidence.
- Ground your explanation in the retrieved guideline excerpts. In guideline_citations, cite each excerpt you rely on by its exact "chunk_id" (or its "source" if it has no chunk_id). Do not cite anything that is not in the excerpts above.
- A risk_band of "indeterminate" means missing inputs could change the band: say so, and use possible_score_range rather than guessing a score.
- If data is insufficient for a confident assessment, say so directly. Do not infer or fabricate values.
- Set requires_clinician_review to true unless you are highly confident and the risk band is low.

Respond ONLY with valid JSON matching this schema:
{schema_json}
"""

RETRY_PROMPT_PREFIX = """CRITICAL: Your previous response failed JSON schema validation.
Respond strictly with a single valid JSON object adhering to the schema below. Do not include markdown codeblocks or conversational text.

SCHEMA:
{schema_json}

ORIGINAL INSTRUCTIONS & DATA:
"""
