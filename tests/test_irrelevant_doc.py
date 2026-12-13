# tests/test_irrelevant_doc.py
from unittest.mock import MagicMock
from llm.severity_analyzer import SeverityAnalyzer
from llm.clinical_rules import extract_clinical_entities, evaluate_clinical_anchors


def test_irrelevant_doc_entity_extraction():
    non_clinical_text = (
        "Brite Sparks 2026 - Hackathon Guidelines\n"
        "How It Works:\n"
        "1. Use Cases: All use cases will be shared on 21 Aug at 5:00 PM IST.\n"
        "2. Choose One: Review the use cases and select one use case to work on.\n"
        "3. Confirm Your Choice: Email your selected use case to hackathon@britesys.com.\n"
    )
    entities = extract_clinical_entities(non_clinical_text)
    assert len(entities["vitals"]) == 0
    assert len(entities["labs"]) == 0
    assert len(entities["diagnoses"]) == 0
    assert len(entities["symptoms"]) == 0
    assert len(entities["medications"]) == 0

    anchors = evaluate_clinical_anchors(non_clinical_text)
    assert anchors.score == 0
    assert anchors.level == "Low"
    assert len(anchors.clinical_scores) == 0


def test_analyzer_irrelevant_doc_response():
    mock_client = MagicMock()
    mock_client.generate.return_value = '''{
        "severity_score": 0,
        "severity_level": "Low",
        "confidence": 0.0,
        "key_findings": ["Irrelevant document uploaded. The uploaded file does not contain medical or clinical patient data."],
        "missing_data": [],
        "risk_explanation": "The uploaded document is non-clinical and does not contain patient medical data.",
        "evidence": ["Non-clinical document uploaded."],
        "summary": "Irrelevant document uploaded. No clinical or medical content was detected in the file."
    }'''

    analyzer = SeverityAnalyzer(openrouter_client=mock_client)
    result = analyzer.analyze("Brite Sparks 2026 - Hackathon Guidelines. Email your selected use case.")

    assert mock_client.generate.called
    assert result.severity_score == 0
    assert result.severity_level == "Low"
    assert "irrelevant" in result.summary.lower()
    assert result.missing_data == []

def test_analyzer_valid_medical_doc_never_irrelevant():
    medical_text = (
        "Patient 65 yo male presenting with acute shortness of breath and fever. "
        "Vitals: SBP 85, DBP 50, HR 120, RR 32, SpO2 88%, Temp 38.5. "
        "Labs: BUN 28, Creatinine 2.1, Lactate 3.8, Bilirubin 3.5, Albumin 2.5, INR 2.1. "
        "Diagnoses: Sepsis, Pneumonia. Medications: Norepinephrine, Ceftriaxone."
    )
    mock_client = MagicMock()
    # Even if mock client returned generic text, analyzer must enforce clinical severity
    mock_client.generate.return_value = '''{
        "severity_score": 8,
        "severity_level": "High",
        "confidence": 0.95,
        "key_findings": ["Severe hypotension SBP 85", "Tachypnea RR 32", "Lactate 3.8"],
        "missing_data": [],
        "risk_explanation": "Severe septic shock and pneumonia.",
        "evidence": ["NEWS2 >= 7", "qSOFA >= 2"],
        "summary": "High risk septic patient."
    }'''

    analyzer = SeverityAnalyzer(openrouter_client=mock_client)
    result = analyzer.analyze(medical_text)

    assert result.severity_score >= 7
    assert result.severity_level == "High"
    assert "irrelevant" not in result.summary.lower()
    assert len(result.extracted_entities["vitals"]) > 0
    assert len(result.extracted_entities["labs"]) > 0
