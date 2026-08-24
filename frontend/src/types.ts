export type SeverityLevel = "Low" | "Moderate" | "High";

export interface RetrievedChunk {
  text: string;
  source: string;
  distance: number;
  similarity: number;
}

export interface ClinicalScore {
  score: number;
  max_score: number;
  risk?: string;
}

export interface ExtractedEntities {
  vitals?: string[];
  labs?: string[];
  diagnoses?: string[];
  symptoms?: string[];
  medications?: string[];
}

export interface SeverityResult {
  severity_score: number;
  severity_level: SeverityLevel;
  confidence: number;
  key_findings: string[];
  missing_data?: string[];
  risk_explanation?: string;
  evidence: string[];
  summary: string;
  clinical_scores?: Record<string, ClinicalScore>;
  extracted_entities?: ExtractedEntities;
}

export interface AnalyzeResponse {
  extracted_text: string;
  retrieved_chunks: RetrievedChunk[];
  severity_result: SeverityResult;
  raw_model_response: string;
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
