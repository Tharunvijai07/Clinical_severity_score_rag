# tests/rules_engine/test_news2.py
from app.schemas.clinical_data import ExtractedRecord, VitalSigns
from app.rules_engine.news2 import NEWS2


def test_news2_full_data_high_risk():
    record = ExtractedRecord(
        source_document_id="test_001",
        vitals=VitalSigns(
            respiratory_rate=28,
            spo2=90,
            on_supplemental_oxygen=True,
            systolic_bp=85,
            heart_rate=135,
            consciousness="Pain",
            temperature=35.5,
        ),
    )
    result = NEWS2().compute(record)
    assert result.risk_band == "high"
    assert result.score is not None
    assert result.score >= 7
    assert result.missing_inputs == []


def test_news2_low_risk():
    record = ExtractedRecord(
        source_document_id="test_002",
        vitals=VitalSigns(
            respiratory_rate=16,
            spo2=98,
            on_supplemental_oxygen=False,
            systolic_bp=120,
            heart_rate=72,
            consciousness="Alert",
            temperature=36.8,
        ),
    )
    result = NEWS2().compute(record)
    assert result.risk_band == "low"
    assert result.score == 0
    assert result.missing_inputs == []


def test_news2_missing_data_flags_indeterminate():
    record = ExtractedRecord(
        source_document_id="test_003",
        vitals=VitalSigns(
            respiratory_rate=None,
            spo2=None,
            systolic_bp=None,
        ),
    )
    result = NEWS2().compute(record)
    assert result.risk_band == "indeterminate"
    assert result.score is None
    assert "respiratory_rate" in result.missing_inputs
    assert "spo2" in result.missing_inputs
    assert "systolic_bp" in result.missing_inputs
