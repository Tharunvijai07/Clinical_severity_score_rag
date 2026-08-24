# app/extraction/extractor.py
import re
from typing import Optional
from app.schemas.clinical_data import (
    ExtractedRecord,
    VitalSigns,
    LabValues,
    normalize_temperature,
    normalize_bun,
)
from llm.clinical_rules import extract_clinical_entities
from utils.logger import get_logger

logger = get_logger(__name__)


def _extract_number(text: str, aliases: list[str]) -> Optional[float]:
    for alias in aliases:
        pattern = rf"\b{re.escape(alias)}\b\s*[:=\-]?\s*([<>]?\s*\d+(?:\.\d+)?)"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            try:
                val = float(match.group(1).replace("<", "").replace(">", "").strip())
                if 0 <= val <= 10000:
                    return val
            except ValueError:
                continue
    return None


def extract_record_from_text(text: str, document_id: str = "doc_001") -> ExtractedRecord:
    """
    Extract structured clinical parameters from patient report text into a normalized ExtractedRecord.
    """
    logger.info(f"Extracting clinical record from text ({len(text)} chars)")
    
    # 1. Vitals Extraction
    rr = _extract_number(text, ["respiratory rate", "rr", "resp rate", "breaths/min"])
    spo2 = _extract_number(text, ["oxygen saturation", "spo2", "o2 sat", "sa02"])
    sbp = _extract_number(text, ["systolic bp", "sbp", "systolic blood pressure", "systolic"])
    dbp = _extract_number(text, ["diastolic bp", "dbp", "diastolic blood pressure", "diastolic"])

    # Fallback to combined BP format e.g. "BP 85/50", "BP: 120/80"
    if sbp is None or dbp is None:
        bp_match = re.search(r"\b(?:BP|blood\s*pressure)?\s*[:=\-]?\s*(\d{2,3})\s*/\s*(\d{2,3})\b", text, re.IGNORECASE)
        if bp_match:
            try:
                if sbp is None:
                    sbp = float(bp_match.group(1))
                if dbp is None:
                    dbp = float(bp_match.group(2))
            except ValueError:
                pass
    hr = _extract_number(text, ["heart rate", "hr", "pulse", "bpm"])
    temp = _extract_number(text, ["temperature", "temp", "t"])

    # Consciousness level check
    consciousness = "Alert"
    if re.search(r"\b(unresponsive|coma|comatose)\b", text, re.I):
        consciousness = "Unresponsive"
    elif re.search(r"\b(pain|painful stimuli)\b", text, re.I):
        consciousness = "Pain"
    elif re.search(r"\b(voice|verbal|drowsy|somnolent)\b", text, re.I):
        consciousness = "Voice"
    elif re.search(r"\b(confusion|confused|altered mental|altered mentation|gcs\s*<\s*15)\b", text, re.I):
        consciousness = "Altered"

    # Supplemental O2 check
    on_o2 = bool(re.search(r"\b(supplemental o2|oxygen|nasal cannula|mask|fi02|fio2)\b", text, re.I))

    # Normalize temperature
    temp_c = normalize_temperature(temp) if temp is not None else None

    vitals = VitalSigns(
        respiratory_rate=int(rr) if rr is not None else None,
        spo2=int(spo2) if spo2 is not None else None,
        on_supplemental_oxygen=on_o2,
        systolic_bp=int(sbp) if sbp is not None else None,
        diastolic_bp=int(dbp) if dbp is not None else None,
        heart_rate=int(hr) if hr is not None else None,
        consciousness=consciousness,
        temperature=temp_c,
    )

    # 2. Labs Extraction
    bun = _extract_number(text, ["bun", "blood urea nitrogen", "urea"])
    creatinine = _extract_number(text, ["creatinine", "cr", "serum creatinine"])
    bilirubin = _extract_number(text, ["bilirubin", "total bilirubin", "tbil"])
    albumin = _extract_number(text, ["albumin", "alb"])
    inr = _extract_number(text, ["inr"])
    lactate = _extract_number(text, ["lactate", "lactic acid"])
    platelets = _extract_number(text, ["platelets", "plt"])
    wbc = _extract_number(text, ["wbc", "white blood cell", "leukocytes"])
    hemoglobin = _extract_number(text, ["hemoglobin", "hb", "hgb"])
    potassium = _extract_number(text, ["potassium", "k"])
    ph = _extract_number(text, ["ph"])

    labs = LabValues(
        bun=normalize_bun(bun) if bun is not None else None,
        creatinine=creatinine,
        bilirubin=bilirubin,
        albumin=albumin,
        inr=inr,
        lactate=lactate,
        platelets=platelets,
        wbc=wbc,
        hemoglobin=hemoglobin,
        potassium=potassium,
        ph=ph,
    )

    # 3. Age & Classification
    age_val = _extract_number(text, ["age"])
    if age_val is None:
        age_match = re.search(r"\b(\d{1,3})\s*(?:yrs|years\s*old|yo|year\s*old)\b", text, re.IGNORECASE)
        if age_match:
            try:
                age_val = float(age_match.group(1))
            except ValueError:
                age_val = None
    age = age_val
    entities = extract_clinical_entities(text)

    ascites_present = bool(re.search(r"\b(ascites|abdominal fluid)\b", text, re.I)) if "ascites" in text.lower() else None
    encephalopathy_present = bool(re.search(r"\b(encephalopathy|hepatic encephalopathy)\b", text, re.I)) if "encephalopathy" in text.lower() else None

    return ExtractedRecord(
        patient_ref="patient_deidentified",
        age=int(age) if age is not None else None,
        vitals=vitals,
        labs=labs,
        diagnoses=entities.get("diagnoses", []),
        symptoms=entities.get("symptoms", []),
        medications=entities.get("medications", []),
        ascites_present=ascites_present,
        encephalopathy_present=encephalopathy_present,
        source_document_id=document_id,
        extraction_confidence=0.95,
    )
