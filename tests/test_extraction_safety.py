# Regression tests for extraction mistakes that change clinical scores.
from app.extraction.extractor import extract_record_from_text
from app.llm.safety import apply_safety_checks
from app.llm.schema import ReasoningOutput
from app.rules_engine.child_pugh import ChildPugh
from app.rules_engine.curb65 import CURB65
from app.rules_engine.news2 import NEWS2
from app.rules_engine.qsofa import QSOFA
from app.rules_engine.registry import run_applicable_rules
from app.schemas.clinical_data import ExtractedRecord, LabValues, VitalSigns


def _rule(results, name):
    return next((r for r in results if r.rule_name == name), None)


# ── Extraction ───────────────────────────────────────────────────────────────

def test_chest_pain_and_oxygen_saturation_do_not_raise_news2():
    text = (
        "Patient 40 years old. Complaint: chest pain. Alert and oriented. "
        "Oxygen saturation 98% on room air, RR 16, HR 72, BP 120/80, Temp 36.8"
    )
    record = extract_record_from_text(text)
    assert record.vitals.consciousness == "Alert"
    assert record.vitals.on_supplemental_oxygen is False
    news2 = NEWS2().compute(record)
    assert news2.score == 0
    assert news2.risk_band == "low"


def test_oxygen_therapy_is_detected():
    record = extract_record_from_text("SpO2 94% on 2 L/min nasal cannula")
    assert record.vitals.on_supplemental_oxygen is True
    assert extract_record_from_text("SpO2 97%, FiO2 0.40").vitals.on_supplemental_oxygen is True
    assert extract_record_from_text("SpO2 97%").vitals.on_supplemental_oxygen is None


def test_consciousness_levels_require_explicit_documentation():
    assert extract_record_from_text("RR 16").vitals.consciousness is None
    assert extract_record_from_text("Hoarse voice, abdominal pain").vitals.consciousness is None
    assert extract_record_from_text("Responds to pain only").vitals.consciousness == "Pain"
    assert extract_record_from_text("Drowsy, responds to voice").vitals.consciousness == "Voice"
    assert extract_record_from_text("No confusion. Alert.").vitals.consciousness == "Alert"
    assert extract_record_from_text("Patient confused and disoriented").vitals.consciousness == "Altered"
    assert extract_record_from_text("GCS 7").vitals.consciousness == "Unresponsive"


def test_negated_liver_findings():
    record = extract_record_from_text(
        "Cirrhosis follow-up. No ascites. No encephalopathy. Bilirubin 1.0, Albumin 4.0, INR 1.1"
    )
    assert record.ascites_present is False
    assert record.encephalopathy_present is False
    result = ChildPugh().compute(record)
    assert result.score == 5
    assert result.risk_band == "low"


def test_negation_after_term_and_affirmed_mentions():
    assert extract_record_from_text("Ascites: none").ascites_present is False
    assert extract_record_from_text("Ascites present").ascites_present is True
    assert extract_record_from_text("Some text").ascites_present is None
    rec = extract_record_from_text("Tense ascites. Hepatic encephalopathy grade 3.")
    assert rec.ascites_severity == "severe"
    assert rec.encephalopathy_grade == 3


def test_negated_symptoms_and_diagnoses_are_dropped():
    record = extract_record_from_text("Denies fever. No cough. Diagnosis: pneumonia.")
    assert "Fever" not in record.symptoms
    assert "Cough" not in record.symptoms
    assert "PNEUMONIA" in record.diagnoses


def test_date_is_not_read_as_blood_pressure():
    record = extract_record_from_text("Report date 15/08/2026. RR 16, HR 70")
    assert record.vitals.systolic_bp is None
    assert record.vitals.diastolic_bp is None
    record = extract_record_from_text("Seen 12/08. Blood pressure: 130/85")
    assert (record.vitals.systolic_bp, record.vitals.diastolic_bp) == (130, 85)
    record = extract_record_from_text("Pressure 110/70 mmHg")
    assert (record.vitals.systolic_bp, record.vitals.diastolic_bp) == (110, 70)


def test_urea_units_are_converted_to_bun():
    assert extract_record_from_text("Urea 7 mmol/L").labs.bun == 19.6
    assert extract_record_from_text("Urea 42.8 mg/dL").labs.bun == 20.0
    assert extract_record_from_text("Urea 7").labs.bun is None  # unit unknown: not guessed
    assert extract_record_from_text("BUN 28 mg/dL").labs.bun == 28.0
    assert extract_record_from_text("BUN 10 mmol/L").labs.bun == 28.0


def test_si_unit_labs_are_converted():
    record = extract_record_from_text("Creatinine 177 umol/L, Bilirubin 51.3 umol/L, Albumin 30 g/L")
    assert record.labs.creatinine == 2.0
    assert record.labs.bilirubin == 3.0
    assert record.labs.albumin == 3.0


def test_fahrenheit_temperature():
    assert extract_record_from_text("Temp 101.3 F").vitals.temperature == 38.5
    assert extract_record_from_text("Temp 38.5 C").vitals.temperature == 38.5
    assert extract_record_from_text("Temp 38 from triage").vitals.temperature == 38.0


def test_out_of_range_and_single_letter_matches_ignored():
    record = extract_record_from_text("24 hr urine 1500 mL. Vitamin K 5. Stage T 2.")
    assert record.vitals.heart_rate is None
    assert record.labs.potassium is None
    assert record.vitals.temperature is None
    assert extract_record_from_text("Potassium 4.1, K+ 4.1").labs.potassium == 4.1


def test_age_not_taken_from_durations():
    assert extract_record_from_text("Smoker for 30 years").age is None
    assert extract_record_from_text("68-year-old man").age == 68
    assert extract_record_from_text("72 yo female").age == 72


# ── Rules: missing data and applicability ────────────────────────────────────

def test_news2_missing_inputs_cannot_produce_confident_low():
    # Two normal vitals known, everything else missing: could be anything.
    record = ExtractedRecord(vitals=VitalSigns(respiratory_rate=16, heart_rate=70))
    result = NEWS2().compute(record)
    assert result.risk_band == "indeterminate"
    assert result.score is None
    assert result.possible_score_range == (0, 14)


def test_news2_band_is_reported_when_missing_inputs_cannot_change_it():
    record = ExtractedRecord(
        vitals=VitalSigns(respiratory_rate=30, spo2=88, systolic_bp=85, heart_rate=135)
    )
    result = NEWS2().compute(record)
    assert result.risk_band == "high"
    assert result.score is None  # exact score unknown
    assert result.possible_score_range[0] >= 7


def test_news2_single_red_parameter_is_low_medium():
    record = ExtractedRecord(
        vitals=VitalSigns(
            respiratory_rate=16, spo2=98, on_supplemental_oxygen=False,
            systolic_bp=120, heart_rate=72, consciousness="Voice", temperature=36.8,
        )
    )
    result = NEWS2().compute(record)
    assert result.score == 3
    assert result.risk_band == "low-medium"
    assert "single_parameter_score_3" in result.flags


def test_qsofa_one_missing_input_is_indeterminate_when_it_could_matter():
    record = ExtractedRecord(vitals=VitalSigns(respiratory_rate=24, consciousness="Alert"))
    assert QSOFA().compute(record).risk_band == "indeterminate"
    record = ExtractedRecord(vitals=VitalSigns(respiratory_rate=14, consciousness="Alert"))
    # score 0 + at most 1 from missing SBP: still low
    assert QSOFA().compute(record).risk_band == "low"


def test_scores_apply_only_to_their_populations():
    liver_only = ExtractedRecord(
        diagnoses=["CIRRHOSIS"],
        labs=LabValues(bilirubin=1.0, albumin=4.0, inr=1.1),
        ascites_present=False,
        encephalopathy_present=False,
    )
    names = {r.rule_name for r in run_applicable_rules(liver_only)}
    assert "CURB-65" not in names
    assert "qSOFA" not in names
    assert "Child-Pugh" in names

    routine_labs = ExtractedRecord(diagnoses=["PNEUMONIA"], labs=LabValues(albumin=3.9))
    names = {r.rule_name for r in run_applicable_rules(routine_labs)}
    assert {"CURB-65", "qSOFA"} <= names
    assert "Child-Pugh" not in names
    assert CURB65().is_applicable(ExtractedRecord(diagnoses=["Liver cirrhosis"])) is False
    assert ChildPugh().is_applicable(ExtractedRecord(diagnoses=["Liver cirrhosis"])) is True


def test_child_pugh_moderate_ascites_scores_three_and_ignores_sepsis_confusion():
    base = dict(labs=LabValues(bilirubin=1.0, albumin=4.0, inr=1.1), encephalopathy_present=False)
    mild = ChildPugh().compute(ExtractedRecord(ascites_present=True, ascites_severity="mild", **base))
    moderate = ChildPugh().compute(ExtractedRecord(ascites_present=True, ascites_severity="moderate", **base))
    assert moderate.score == mild.score + 1
    confused = ChildPugh().compute(
        ExtractedRecord(vitals=VitalSigns(consciousness="Altered"), ascites_present=False, **base)
    )
    assert confused.score == 5


# ── LLM safety checks ────────────────────────────────────────────────────────

def test_review_can_only_be_waived_for_fully_determinate_low_results():
    low = ExtractedRecord(
        vitals=VitalSigns(
            respiratory_rate=16, spo2=98, on_supplemental_oxygen=False,
            systolic_bp=120, heart_rate=72, consciousness="Alert", temperature=36.8,
        )
    )
    rules = run_applicable_rules(low)
    chunks = [{"chunk_id": "rcp_news2_01", "source": "RCP", "text": "..."}]
    waived = ReasoningOutput(
        clinical_narrative="n", risk_explanation="r", confidence="high",
        requires_clinician_review=False, guideline_citations=["rcp_news2_01"],
    )
    corrected, unverified = apply_safety_checks(waived, rules, chunks)
    assert corrected.requires_clinician_review is False
    assert unverified == []

    hallucinated = waived.model_copy(update={"guideline_citations": ["Invented 2099"]})
    corrected, unverified = apply_safety_checks(hallucinated, rules, chunks)
    assert corrected.requires_clinician_review is True
    assert corrected.guideline_citations == []
    assert unverified == ["Invented 2099"]
