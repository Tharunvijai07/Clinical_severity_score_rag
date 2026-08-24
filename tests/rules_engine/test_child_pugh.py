# tests/rules_engine/test_child_pugh.py
from app.schemas.clinical_data import ExtractedRecord, VitalSigns, LabValues
from app.rules_engine.child_pugh import ChildPugh


def test_child_pugh_class_c_severe():
    record = ExtractedRecord(
        source_document_id="test_cp_1",
        vitals=VitalSigns(consciousness="Pain"),
        labs=LabValues(
            bilirubin=4.5,
            albumin=2.2,
            inr=2.5,
        ),
        ascites_present=True,
        encephalopathy_present=True,
    )
    result = ChildPugh().compute(record)
    assert result.score is not None
    assert result.score >= 10
    assert result.risk_band == "high"


def test_child_pugh_class_a_mild():
    record = ExtractedRecord(
        source_document_id="test_cp_2",
        vitals=VitalSigns(consciousness="Alert"),
        labs=LabValues(
            bilirubin=1.0,
            albumin=4.0,
            inr=1.1,
        ),
        ascites_present=False,
        encephalopathy_present=False,
    )
    result = ChildPugh().compute(record)
    assert result.score == 5
    assert result.risk_band == "low"
