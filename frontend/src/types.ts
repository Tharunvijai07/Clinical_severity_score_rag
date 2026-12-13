/*
 * Types for the rules-engine assessment API (app/api/routes_assessment.py).
 *
 * The shape mirrors the dict returned by app/pipeline.py::run_assessment:
 * the rules engine produces `rule_results` (the scores), and the LLM produces
 * `reasoning` (an explanation of those scores). The LLM never sets a score.
 */

/** Risk band set by a rule. "indeterminate" means too many inputs were missing to score. */
export type RiskBand = "low" | "medium" | "high" | "indeterminate";

/** One clinical rule's output (mirrors app/rules_engine/base.py::RuleResult). */
export interface RuleResult {
  rule_name: string;
  /** null when the rule is indeterminate. */
  score: number | null;
  max_score: number | null;
  risk_band: RiskBand | string;
  missing_inputs: string[];
  inputs_used: Record<string, string | number | boolean | null>;
  applicable: boolean;
  reason_not_applicable: string | null;
  version: string;
}

/** LLM explanation of the rule results (mirrors app/llm/schema.py::ReasoningOutput). */
export interface Reasoning {
  clinical_narrative: string;
  missing_data_flagged: string[];
  risk_explanation: string;
  guideline_citations: string[];
  confidence: "high" | "medium" | "low";
  requires_clinician_review: boolean;
}

/** A guideline chunk retrieved from the vector store (app/rag/retriever.py). */
export interface RetrievedChunk {
  text: string;
  source: string;
  similarity: number;
  metadata?: Record<string, unknown>;
}

/** Structured values parsed from the report (mirrors app/schemas/clinical_data.py). */
export interface ExtractedRecord {
  patient_ref: string;
  age: number | null;
  vitals: Record<string, string | number | boolean | null>;
  labs: Record<string, number | null>;
  diagnoses: string[];
  symptoms: string[];
  medications: string[];
  ascites_present: boolean | null;
  encephalopathy_present: boolean | null;
  source_document_id: string;
  extraction_confidence: number | null;
}

/** Response of POST /api/assessment/upload and POST /api/assessment/text. */
export interface AssessmentResponse {
  assessment_id: string;
  source_document_id: string;
  patient_ref: string;
  rule_results: RuleResult[];
  /** Registered rules that did not run because the report had nothing they apply to. */
  rules_not_applicable: string[];
  retrieved_chunks: RetrievedChunk[];
  reasoning: Reasoning;
  extracted_record: ExtractedRecord;
  /** Raw text the assessment was built from (PDF text or the submitted text). */
  extracted_text: string;
  generated_at: string;
}

export interface KnowledgeBaseStatus {
  ready: boolean;
  chunk_count: number;
  collection_name: string;
}

export interface BuildStatus extends KnowledgeBaseStatus {
  running: boolean;
  progress: number;
  message: string;
  error: string | null;
}
