# tests/rules_engine/test_curb65.py
from app.schemas.clinical_data import ExtractedRecord, VitalSigns, LabValues
from app.rules_engine.curb65 import CURB65


def test_curb65_high_risk():
    record = ExtractedRecord(
        source_document_id="test_curb_1",
        age=70,
        vitals=VitalSigns(
            respiratory_rate=32,
            systolic_bp=85,
            diastolic_bp=55,
            consciousness="Voice",
        ),
        labs=LabValues(bun=25.0),
    )
    result = CURB65().compute(record)
    assert result.score == 5
    assert result.risk_band == "high"


def test_curb65_low_risk():
    record = ExtractedRecord(
        source_document_id="test_curb_2",
        age=45,
        vitals=VitalSigns(
            respiratory_rate=18,
            systolic_bp=125,
            diastolic_bp=80,
            consciousness="Alert",
        ),
        labs=LabValues(bun=12.0),
    )
    result = CURB65().compute(record)
    assert result.score == 0
    assert result.risk_band == "low"
