# tests/rules_engine/test_qsofa.py
from app.schemas.clinical_data import ExtractedRecord, VitalSigns
from app.rules_engine.qsofa import QSOFA


def test_qsofa_high_risk():
    record = ExtractedRecord(
        source_document_id="test_qsofa_1",
        vitals=VitalSigns(
            respiratory_rate=24,
            systolic_bp=95,
            consciousness="Altered",
        ),
    )
    result = QSOFA().compute(record)
    assert result.score == 3
    assert result.risk_band == "high"


def test_qsofa_low_risk():
    record = ExtractedRecord(
        source_document_id="test_qsofa_2",
        vitals=VitalSigns(
            respiratory_rate=14,
            systolic_bp=120,
            consciousness="Alert",
        ),
    )
    result = QSOFA().compute(record)
    assert result.score == 0
    assert result.risk_band == "low"
