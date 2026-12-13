# tests/test_pipeline.py
from unittest.mock import patch
from app.schemas.clinical_data import ExtractedRecord, VitalSigns, LabValues
from app.rules_engine.registry import run_applicable_rules
from app.llm.schema import ReasoningOutput
from app.pipeline import run_assessment
from app.extraction.extractor import extract_record_from_text


def test_extraction_and_rules_execution():
    text = (
        "Patient 68 yrs old with severe pneumonia and dyspnea. "
        "Vitals: RR 32, SpO2 88%, Temp 38.5 C, HR 125, BP 85/50. "
        "Labs: BUN 28 mg/dL, Creatinine 2.1, Lactate 3.8."
    )
    record = extract_record_from_text(text, document_id="doc_test_01")
    assert record.age == 68
    assert record.vitals.respiratory_rate == 32
    assert record.vitals.spo2 == 88
    assert record.vitals.systolic_bp == 85
    assert record.labs.bun == 28.0

    rules = run_applicable_rules(record)
    assert len(rules) >= 3

    # Check NEWS2 high risk
    news2_rule = next(r for r in rules if r.rule_name == "NEWS2")
    assert news2_rule.risk_band == "high"

    # Check qSOFA high risk (RR>=22, SBP<=100)
    qsofa_rule = next(r for r in rules if r.rule_name == "qSOFA")
    assert qsofa_rule.risk_band == "high"

    # Check CURB-65 high risk (Age>=65, RR>=30, BUN>19, SBP<90)
    curb_rule = next(r for r in rules if r.rule_name == "CURB-65")
    assert curb_rule.risk_band == "high"


@patch("app.pipeline.retrieve_relevant_guidance")
@patch("app.pipeline.build_reasoning")
def test_full_pipeline_run(mock_build_reasoning, mock_retrieve):
    mock_retrieve.return_value = [
        {"text": "CURB-65 >= 3 suggests severe pneumonia.", "metadata": {"source": "pneumonia.txt"}, "similarity": 0.82, "source": "pneumonia.txt"}
    ]
    mock_reasoning = ReasoningOutput(
        clinical_narrative="Patient exhibits severe respiratory distress and hypotension requiring immediate medical attention.",
        missing_data_flagged=[],
        risk_explanation="Elevated NEWS2 and CURB-65 scores due to tachypnea (RR 32), hypotension (SBP 85), and elevated BUN.",
        guideline_citations=["NICE_Pneumonia_Guideline_v1"],
        confidence="high",
        requires_clinician_review=True,
    )
    mock_build_reasoning.return_value = mock_reasoning

    record = ExtractedRecord(
        source_document_id="doc_mock",
        age=72,
        vitals=VitalSigns(respiratory_rate=30, spo2=91, systolic_bp=88, heart_rate=120),
        labs=LabValues(bun=24.0, creatinine=1.8),
    )

    assessment = run_assessment(record)

    assert "assessment_id" in assessment
    assert assessment["source_document_id"] == "doc_mock"
    assert len(assessment["rule_results"]) > 0
    assert assessment["reasoning"]["confidence"] == "high"
    assert assessment["reasoning"]["requires_clinician_review"] is True

    # The UI reads these extra fields from the rules-engine response
    assert assessment["retrieved_chunks"][0]["source"] == "pneumonia.txt"
    assert assessment["extracted_record"]["age"] == 72
    assert isinstance(assessment["rules_not_applicable"], list)
    rule_names = {r["rule_name"] for r in assessment["rule_results"]}
    assert rule_names.isdisjoint(assessment["rules_not_applicable"])

    # The same chunks that are returned must be the ones passed to the LLM
    assert mock_build_reasoning.call_args.kwargs["chunks"] == mock_retrieve.return_value
