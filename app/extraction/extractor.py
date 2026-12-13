import re
from typing import Optional
from app.schemas.clinical_data import (
    ExtractedRecord,
    VitalSigns,
    LabValues,
    normalize_albumin,
    normalize_bilirubin,
    normalize_bun,
    normalize_creatinine,
    normalize_temperature,
    urea_to_bun,
)
from llm.clinical_rules import extract_clinical_entities
from utils.logger import get_logger

logger = get_logger(__name__)

# A term must not be glued to other letters/digits ("hr" must not match "three", "k" is never used).
_LEFT = r"(?<![A-Za-z0-9])"
_RIGHT = r"(?![A-Za-z0-9])"
_NUMBER = r"([<>]?\s*\d+(?:\.\d+)?)"
_UNIT = r"\s*([A-Za-zµμ°%][A-Za-zµμ°%/0-9^.]*)?"

# Words that negate a finding when they appear shortly before it in the same clause
# (NegEx-style: a few words of scope, ended by punctuation or "but"/"however").
_NEGATION_BEFORE = re.compile(
    r"(?<![A-Za-z])(no|not|denies|denied|without|negative for|absence of|free of|nil|never)(?![A-Za-z])",
    re.IGNORECASE,
)
_SCOPE_BREAK = re.compile(r"[.;,\n]|\b(but|however|although|except)\b", re.IGNORECASE)
_NEGATION_SCOPE_WORDS = 6
# A finding followed by "none", "absent", "negative" etc. ("Ascites: none").
_NEGATION_AFTER = re.compile(r"^\s*[:\-]?\s*(none|absent|no|negative|nil|not present|not seen)\b", re.IGNORECASE)


def _value_matches(text: str, aliases: list[str]):
    for alias in aliases:
        pattern = rf"{_LEFT}{re.escape(alias)}{_RIGHT}\s*[:=\-]?\s*{_NUMBER}{_UNIT}"
        yield from re.finditer(pattern, text, flags=re.IGNORECASE)


def _extract_value(
    text: str,
    aliases: list[str],
    lo: float,
    hi: float,
) -> tuple[Optional[float], str]:
    """
    Return (value, unit) for the first alias match whose value falls in [lo, hi].
    Out-of-range values (e.g. "24 hr urine 1500 mL") are skipped, not accepted.
    """
    for match in _value_matches(text, aliases):
        try:
            val = float(match.group(1).replace("<", "").replace(">", "").strip())
        except ValueError:
            continue
        if lo <= val <= hi:
            return val, (match.group(2) or "")
    return None, ""


def _extract_number(text: str, aliases: list[str], lo: float = 0, hi: float = 10000) -> Optional[float]:
    return _extract_value(text, aliases, lo, hi)[0]


def _extract_suffix(text: str, suffix_pattern: str, lo: float, hi: float) -> Optional[float]:
    """Match values written with the unit after the number, e.g. '120 bpm'."""
    for match in re.finditer(rf"{_LEFT}(\d+(?:\.\d+)?)\s*{suffix_pattern}", text, re.IGNORECASE):
        val = float(match.group(1))
        if lo <= val <= hi:
            return val
    return None


def _is_negated(text: str, start: int, end: int) -> bool:
    before = text[max(0, start - 120):start]
    breaks = list(_SCOPE_BREAK.finditer(before))
    if breaks:
        before = before[breaks[-1].end():]
    before = " ".join(before.split()[-_NEGATION_SCOPE_WORDS:])
    after = text[end:end + 20]
    return bool(_NEGATION_BEFORE.search(before) or _NEGATION_AFTER.search(after))


def find_affirmed(text: str, pattern: str) -> Optional[bool]:
    """
    True if the pattern is mentioned without negation, False if every mention is negated
    ("no ascites", "ascites: none"), None if it is not mentioned at all.
    """
    matches = list(re.finditer(pattern, text, re.IGNORECASE))
    if not matches:
        return None
    return any(not _is_negated(text, m.start(), m.end()) for m in matches)


def _extract_consciousness(text: str) -> Optional[str]:
    """AVPU/confusion level, only from explicit documentation. None when not documented."""
    levels = [
        ("Unresponsive", r"\b(unresponsive|coma|comatose|avpu\s*[:=\-]?\s*u)\b"),
        ("Pain", r"\b(respon\w*\s+(only\s+)?to\s+pain(ful\s+stimuli)?|avpu\s*[:=\-]?\s*p)\b"),
        ("Voice", r"\b(respon\w*\s+(only\s+)?to\s+(voice|verbal\s+stimuli)|drowsy|somnolent|lethargic|obtunded|avpu\s*[:=\-]?\s*v)\b"),
        ("Altered", r"\b(confusion|confused|disorient\w*|delirium|delirious|altered\s+(mental\s+status|mentation|sensorium|consciousness)|new\s+confusion)\b"),
    ]
    for level, pattern in levels:
        if find_affirmed(text, pattern):
            return level
    gcs = re.search(r"\bgcs\s*[:=\-]?\s*(\d{1,2})\b", text, re.IGNORECASE)
    if gcs:
        value = int(gcs.group(1))
        if 3 <= value <= 15:
            if value <= 8:
                return "Unresponsive"
            return "Alert" if value == 15 else "Altered"
    if find_affirmed(text, r"\b(alert|a\s*&\s*o\s*x?\s*[34]|oriented|avpu\s*[:=\-]?\s*a)\b"):
        return "Alert"
    return None


def _extract_supplemental_oxygen(text: str) -> Optional[bool]:
    """True/False only when oxygen therapy or room air is documented; None otherwise."""
    if re.search(r"\broom\s+air\b", text, re.IGNORECASE):
        if not find_affirmed(text, r"\b(nasal\s+cannula|non[- ]?rebreather|venturi|face\s*mask|oxygen\s+mask|high[- ]flow)\b"):
            return False
    fio2 = re.search(r"\bfio2\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(%)?", text, re.IGNORECASE)
    if fio2:
        val = float(fio2.group(1))
        fraction = val / 100 if (fio2.group(2) or val > 1) else val
        if fraction > 0.21:
            return True
        return False
    o2_terms = (
        r"\b(on\s+(supplemental\s+)?(o2|oxygen)|supplemental\s+(o2|oxygen)|oxygen\s+therapy|nasal\s+cannula|"
        r"non[- ]?rebreather|venturi|face\s*mask|oxygen\s+mask|o2\s+mask|high[- ]flow\s+(nasal|oxygen)|"
        r"\d+(\.\d+)?\s*l\s*/?\s*min\b|\d+\s*lpm\b)"
    )
    return find_affirmed(text, o2_terms)


def _extract_blood_pressure(text: str) -> tuple[Optional[float], Optional[float]]:
    """Combined 'BP 120/80' or '120/80 mmHg'. A bare 'NN/NN' (e.g. a date) is not a BP."""
    patterns = [
        r"(?:\bBP\b|\bblood\s*pressure\b|\bNIBP\b|\bABP\b)\s*[:=\-]?\s*(\d{2,3})\s*/\s*(\d{2,3})\b",
        r"\b(\d{2,3})\s*/\s*(\d{2,3})\s*mm\s*hg\b",
    ]
    for pattern in patterns:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            sbp, dbp = float(m.group(1)), float(m.group(2))
            if 50 <= sbp <= 260 and 20 <= dbp <= 160 and sbp > dbp:
                return sbp, dbp
    return None, None


def _extract_age(text: str) -> Optional[int]:
    age = _extract_number(text, ["age"], 0, 120)
    if age is None:
        m = re.search(
            r"\b(\d{1,3})\s*[- ]?\s*(?:yrs?|years?)\s*[- ]?\s*old\b|\b(\d{1,3})\s*(?:yo|y/o|y\.o\.)(?![A-Za-z])",
            text,
            re.IGNORECASE,
        )
        if m:
            age = float(m.group(1) or m.group(2))
    if age is None or not (0 <= age <= 120):
        return None
    return int(age)


def _extract_ascites(text: str) -> tuple[Optional[bool], Optional[str]]:
    present = find_affirmed(text, r"\bascites\b")
    if not present:
        return present, None
    if re.search(r"\b(moderate|severe|tense|massive|gross|large|refractory)\s+(volume\s+)?ascites\b", text, re.I):
        return True, "severe" if re.search(r"\b(severe|tense|massive|refractory)\s+ascites\b", text, re.I) else "moderate"
    if re.search(r"\b(mild|slight|minimal|small|trace)\s+(volume\s+)?ascites\b", text, re.I):
        return True, "mild"
    return True, None


def _extract_encephalopathy(text: str) -> tuple[Optional[bool], Optional[int]]:
    present = find_affirmed(text, r"\b(hepatic\s+)?encephalopathy\b")
    if not present:
        return present, None
    grade = re.search(r"encephalopathy[^.;\n]{0,20}?grade\s*([1-4]|i{1,3}|iv)\b|grade\s*([1-4]|i{1,3}|iv)\s+(hepatic\s+)?encephalopathy", text, re.I)
    if grade:
        g = (grade.group(1) or grade.group(2)).lower()
        roman = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
        return True, roman.get(g, int(g) if g.isdigit() else None)
    return True, None


def _affirmed_entities(text: str, items: list[str]) -> list[str]:
    """Drop diagnoses/symptoms that are only mentioned negated ('no fever')."""
    kept = []
    for item in items:
        if find_affirmed(text, rf"\b{re.escape(item)}\b") is not False:
            kept.append(item)
    return kept


def extract_record_from_text(text: str, document_id: str = "doc_001") -> ExtractedRecord:
    """
    Extract structured clinical parameters from patient report text into a normalized ExtractedRecord.
    Anything not documented is left as None so the rules engine reports it as missing.
    """
    logger.info(f"Extracting clinical record from text ({len(text)} chars)")

    # 1. Vitals
    rr = _extract_number(text, ["respiratory rate", "resp rate", "rr"], 2, 80)
    if rr is None:
        rr = _extract_suffix(text, r"breaths\s*/?\s*min", 2, 80)
    spo2 = _extract_number(text, ["oxygen saturation", "spo2", "o2 sat", "o2 sats", "sats", "sao2"], 50, 100)
    sbp = _extract_number(text, ["systolic bp", "systolic blood pressure", "sbp", "systolic"], 50, 260)
    dbp = _extract_number(text, ["diastolic bp", "diastolic blood pressure", "dbp", "diastolic"], 20, 160)
    if sbp is None or dbp is None:
        combined_sbp, combined_dbp = _extract_blood_pressure(text)
        sbp = sbp if sbp is not None else combined_sbp
        dbp = dbp if dbp is not None else combined_dbp
    hr = _extract_number(text, ["heart rate", "pulse rate", "pulse", "hr"], 20, 250)
    if hr is None:
        hr = _extract_suffix(text, r"bpm\b", 20, 250)

    temp_val, temp_unit = _extract_value(text, ["temperature", "temp"], 25, 113)
    temp_c = normalize_temperature(temp_val, temp_unit) if temp_val is not None else None
    if temp_c is not None and not (25 <= temp_c <= 45):
        temp_c = None

    vitals = VitalSigns(
        respiratory_rate=int(rr) if rr is not None else None,
        spo2=int(spo2) if spo2 is not None else None,
        on_supplemental_oxygen=_extract_supplemental_oxygen(text),
        systolic_bp=int(sbp) if sbp is not None else None,
        diastolic_bp=int(dbp) if dbp is not None else None,
        heart_rate=int(hr) if hr is not None else None,
        consciousness=_extract_consciousness(text),
        temperature=temp_c,
    )

    # 2. Labs (converted to the units the rules expect)
    bun_val, bun_unit = _extract_value(text, ["bun", "blood urea nitrogen"], 0, 300)
    bun = normalize_bun(bun_val, bun_unit) if bun_val is not None else None
    if bun is None:
        urea_val, urea_unit = _extract_value(text, ["serum urea", "urea"], 0, 300)
        if urea_val is not None:
            bun = urea_to_bun(urea_val, urea_unit)
            if bun is None:
                logger.warning("Urea found without a unit; it is not used as BUN because mmol/L and mg/dL overlap.")

    cr_val, cr_unit = _extract_value(text, ["serum creatinine", "creatinine", "creat", "cr"], 0, 2000)
    bili_val, bili_unit = _extract_value(text, ["total bilirubin", "bilirubin", "tbil", "t bili"], 0, 1000)
    alb_val, alb_unit = _extract_value(text, ["serum albumin", "albumin", "alb"], 0, 70)

    labs = LabValues(
        bun=bun,
        # Without a unit, creatinine > 20 can only be umol/L and albumin > 10 only g/L.
        creatinine=normalize_creatinine(cr_val, cr_unit or ("umol/L" if (cr_val or 0) > 20 else "")) if cr_val is not None else None,
        bilirubin=normalize_bilirubin(bili_val, bili_unit) if bili_val is not None else None,
        albumin=normalize_albumin(alb_val, alb_unit or ("g/L" if (alb_val or 0) > 10 else "")) if alb_val is not None else None,
        inr=_extract_number(text, ["inr"], 0.5, 15),
        lactate=_extract_number(text, ["lactate", "lactic acid"], 0, 30),
        platelets=_extract_number(text, ["platelets", "platelet count", "plt"], 0, 2000),
        wbc=_extract_number(text, ["wbc", "white blood cell count", "white blood cells", "white blood cell", "leukocytes"], 0, 500),
        hemoglobin=_extract_number(text, ["hemoglobin", "haemoglobin", "hgb", "hb"], 1, 25),
        potassium=_extract_number(text, ["potassium", "serum potassium", "k+"], 1, 10),
        ph=_extract_number(text, ["ph"], 6.5, 8.0),
    )

    # 3. Demographics, entities, liver findings
    entities = extract_clinical_entities(text)
    ascites_present, ascites_severity = _extract_ascites(text)
    encephalopathy_present, encephalopathy_grade = _extract_encephalopathy(text)

    return ExtractedRecord(
        patient_ref="patient_deidentified",
        age=_extract_age(text),
        vitals=vitals,
        labs=labs,
        diagnoses=_affirmed_entities(text, entities.get("diagnoses", [])),
        symptoms=_affirmed_entities(text, entities.get("symptoms", [])),
        medications=entities.get("medications", []),
        ascites_present=ascites_present,
        ascites_severity=ascites_severity,
        encephalopathy_present=encephalopathy_present,
        encephalopathy_grade=encephalopathy_grade,
        source_document_id=document_id,
        extraction_confidence=0.95,
    )
