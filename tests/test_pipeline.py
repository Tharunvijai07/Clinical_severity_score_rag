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


@patch("app.pipeline.log_assessment_audit")
@patch("app.pipeline.retrieve_guidance_for_assessment")
@patch("app.pipeline.build_reasoning_with_raw")
def test_full_pipeline_run(mock_build_reasoning, mock_retrieve, mock_audit):
    mock_retrieve.return_value = [
        {"chunk_id": "nice_cap_001", "text": "CURB-65 >= 3 indicates severe pneumonia.", "metadata": {"source": "NICE"}, "similarity": 0.82, "source": "NICE"},
    ]
    mock_reasoning = ReasoningOutput(
        clinical_narrative="Patient exhibits severe respiratory distress and hypotension requiring immediate medical attention.",
        missing_data_flagged=[],
        risk_explanation="Elevated NEWS2 and CURB-65 scores due to tachypnea (RR 32), hypotension (SBP 85), and elevated BUN.",
        guideline_citations=["NICE_Pneumonia_Guideline_v1", "Made_Up_Guideline_2099"],
        confidence="high",
        requires_clinician_review=True,
    )
    mock_build_reasoning.return_value = (mock_reasoning, '{"raw": "llm text"}')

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
    assert assessment["retrieved_chunks"][0]["source"] == "NICE"
    # The chunks retrieved by the pipeline are the ones handed to the LLM
    assert mock_build_reasoning.call_args.kwargs["chunks"] == mock_retrieve.return_value
    # Citations not matching a retrieved chunk are separated out
    assert assessment["reasoning"]["guideline_citations"] == ["NICE_Pneumonia_Guideline_v1"]
    assert assessment["unverified_citations"] == ["Made_Up_Guideline_2099"]
    # The audit records the chunks actually retrieved and the raw LLM text
    audit_kwargs = mock_audit.call_args.kwargs
    assert audit_kwargs["retrieved_chunk_ids"] == ["nice_cap_001"]
    assert audit_kwargs["raw_llm_output"] == '{"raw": "llm text"}'


@patch("app.pipeline.log_assessment_audit")
@patch("app.pipeline.retrieve_guidance_for_assessment", return_value=[])
@patch("app.pipeline.build_reasoning_with_raw")
def test_pipeline_forces_clinician_review_when_llm_waives_it(mock_build_reasoning, _mock_retrieve, _mock_audit):
    mock_build_reasoning.return_value = (
        ReasoningOutput(
            clinical_narrative="n", risk_explanation="r", confidence="high",
            requires_clinician_review=False,
        ),
        "{}",
    )
    record = ExtractedRecord(
        vitals=VitalSigns(respiratory_rate=30, spo2=90, systolic_bp=85, heart_rate=130),
    )
    assessment = run_assessment(record)
    assert assessment["reasoning"]["requires_clinician_review"] is True


@patch("app.pipeline.retrieve_guidance_for_assessment", return_value=[])
@patch("app.pipeline.build_reasoning_with_raw")
def test_pipeline_fails_when_audit_cannot_be_saved(mock_build_reasoning, _mock_retrieve):
    import pytest
    from app.audit import audit_logger
    mock_build_reasoning.return_value = (
        ReasoningOutput(clinical_narrative="n", risk_explanation="r"), "{}",
    )
    with patch.object(audit_logger.sqlite3, "connect", side_effect=audit_logger.sqlite3.OperationalError("disk full")):
        with pytest.raises(audit_logger.AuditLogError):
            run_assessment(ExtractedRecord())
