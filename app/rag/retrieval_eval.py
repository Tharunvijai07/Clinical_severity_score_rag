# app/rag/retrieval_eval.py
import sys

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from typing import Any
from app.rag.retriever import retrieve_relevant_guidance
from utils.logger import get_logger

logger = get_logger(__name__)

# 15-20 Benchmark Clinical Queries representing rules engine conditions
EVAL_QUERIES = [
    "NEWS2 high risk, tachypnea, hypotension, supplemental oxygen, early warning score",
    "qSOFA score 2, suspected sepsis, elevated blood lactate, organ failure",
    "CURB-65 pneumonia severity score, confusion, elevated urea BUN, age over 65",
    "Child-Pugh liver disease class C, ascites, elevated bilirubin, low albumin",
    "Acute kidney injury, elevated serum creatinine, hyperkalemia, oliguria",
    "Diabetic ketoacidosis, acidemia pH < 7.35, hyperglycemia, ketonemia",
    "Congestive heart failure exacerbation, elevated BNP, peripheral edema, dyspnea",
    "COPD acute exacerbation, hypoxemia, respiratory acidosis",
    "Sepsis protocols, IV fluid resuscitation, empiric antibiotic coverage",
    "Pneumonia mortality risk assessment, inpatient vs outpatient disposition",
    "Hepatic encephalopathy grade, cirrhosis complications, INR prolongation",
    "Severe thrombocytopenia, bleeding risk, platelet transfusion threshold",
    "Hypertensive emergency, end-organ damage, blood pressure reduction protocol",
    "Myocardial infarction, elevated troponin, chest pain triage",
    "Hyperkalemia management, ECG changes, potassium lowering therapy",
    "Asthma exacerbation, peak expiratory flow, bronchodilator protocol",
]


def run_retrieval_evaluation(top_k: int = 3) -> dict[str, Any]:
    """
    Run evaluation suite over benchmark clinical queries and report retrieval metrics.
    """
    print("\n" + "=" * 70)
    print("  Clinical Knowledge Base - Retrieval Quality Evaluation")
    print("=" * 70 + "\n")

    total_queries = len(EVAL_QUERIES)
    successful_retrievals = 0
    results_summary = []

    for idx, query in enumerate(EVAL_QUERIES, 1):
        chunks = retrieve_relevant_guidance(query, top_k=top_k)
        has_results = len(chunks) > 0
        if has_results:
            successful_retrievals += 1

        top_match = chunks[0] if chunks else None
        source_info = top_match.get("source", "N/A") if top_match else "N/A"
        similarity = top_match.get("similarity", 0.0) if top_match else 0.0

        results_summary.append({
            "query": query,
            "results_count": len(chunks),
            "top_source": source_info,
            "top_similarity": similarity,
            "top_text_sample": top_match["text"][:100] + "..." if top_match else "No match",
        })

        print(f"[{idx:02d}/{total_queries:02d}] Query: '{query[:50]}...'")
        print(f"       Results: {len(chunks)} | Top Source: {source_info} | Sim: {similarity:.2%}")
        if top_match:
            print(f"       Sample: {top_match['text'][:90]}...\n")
        else:
            print("       ⚠️ No chunks retrieved.\n")

    success_rate = (successful_retrievals / total_queries) * 100.0
    print("=" * 70)
    print(f"Evaluation Complete: {successful_retrievals}/{total_queries} queries retrieved relevant guidance ({success_rate:.1f}% hit rate).")
    print("=" * 70 + "\n")

    return {
        "total_queries": total_queries,
        "successful_retrievals": successful_retrievals,
        "success_rate": success_rate,
        "results": results_summary,
    }


if __name__ == "__main__":
    run_retrieval_evaluation()
