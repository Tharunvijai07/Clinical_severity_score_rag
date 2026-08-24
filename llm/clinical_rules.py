"""
llm/clinical_rules.py
─────────────────────────
Standardized Clinical Rules Engine & Entity Extractor.

Calculates standard clinical risk scores:
  • qSOFA (Quick SOFA for Sepsis Risk)
  • CURB-65 (Pneumonia Mortality Risk)
  • NEWS2 (National Early Warning Score 2)
  • Child-Pugh (Liver Failure Score)
  • Lab/Vital Abnormalities & Entity Classification
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ClinicalAnchorAssessment:
    """Structured summary of clinical rule evaluations and extracted entities."""

    score: int
    level: str
    clinical_scores: dict[str, dict[str, Any]] = field(default_factory=dict)
    extracted_entities: dict[str, list[str]] = field(default_factory=dict)
    findings: list[str] = field(default_factory=list)

    def to_prompt_block(self) -> str:
        findings_str = (
            "\n".join(f"- {finding}" for finding in self.findings)
            if self.findings
            else "- No major automated severity anchors detected."
        )

        scores_str = []
        for name, data in self.clinical_scores.items():
            if "score" in data and "max_score" in data:
                scores_str.append(f"{name}: {data['score']}/{data['max_score']} ({data.get('risk', 'N/A')})")
        scores_block = "\n".join(f"- {s}" for s in scores_str) if scores_str else "- None calculated."

        return (
            f"Rule-based baseline severity: {self.level} ({self.score}/10)\n"
            f"Calculated Clinical Risk Scores:\n{scores_block}\n"
            f"Detected Rule Findings:\n{findings_str}"
        )


_LAB_ALIASES = {
    "creatinine": ["creatinine", "cr", "serum creatinine"],
    "bun": ["bun", "blood urea nitrogen", "urea"],
    "potassium": ["potassium", "k", "serum potassium"],
    "sodium": ["sodium", "na", "serum sodium"],
    "chloride": ["chloride", "cl", "serum chloride"],
    "bicarbonate": ["bicarbonate", "hco3", "hco3-", "bicarb", "co2"],
    "glucose": ["glucose", "glu", "blood glucose"],
    "calcium": ["calcium", "ca", "serum calcium"],
    "magnesium": ["magnesium", "mg", "serum magnesium"],
    "phosphate": ["phosphate", "phosphorus", "po4"],
    "ast": ["ast", "sgot"],
    "alt": ["alt", "sgpt"],
    "alk_phos": ["alkaline phosphatase", "alk phos", "alp"],
    "total_protein": ["total protein", "tp"],
    "albumin": ["albumin", "alb"],
    "bilirubin": ["bilirubin", "total bilirubin", "tbil"],
    "hemoglobin": ["hemoglobin", "hb", "hgb"],
    "hematocrit": ["hematocrit", "hct"],
    "platelets": ["platelets", "plt"],
    "wbc": ["wbc", "white blood cell", "leukocytes"],
    "rbc": ["rbc", "red blood cell"],
    "inr": ["inr"],
    "pt": ["pt", "prothrombin time"],
    "ptt": ["ptt", "aptt"],
    "lactate": ["lactate", "lactic acid"],
    "ph": ["ph"],
    "troponin": ["troponin", "trop i", "hs-troponin"],
    "bnp": ["bnp", "nt-probnp"],
    "crp": ["crp", "c-reactive protein"],
    "esr": ["esr", "sed rate"],
    "d_dimer": ["d-dimer", "ddimer"],
    "procalcitonin": ["procalcitonin", "pct"],
    "egfr": ["egfr", "gfr"],
    "tsh": ["tsh"],
    "hba1c": ["hba1c", "a1c"],
    "oxygen_saturation": ["oxygen saturation", "spo2", "o2 sat"],
    "systolic_bp": ["systolic bp", "sbp", "systolic blood pressure"],
    "diastolic_bp": ["diastolic bp", "dbp", "diastolic blood pressure"],
    "respiratory_rate": ["respiratory rate", "rr", "resp rate"],
    "heart_rate": ["heart rate", "hr", "pulse"],
    "temperature": ["temperature", "temp"],
    "age": ["age", "yrs", "years old"],
}


def _extract_value(text: str, aliases: list[str]) -> float | None:
    for alias in aliases:
        pattern = rf"\b{re.escape(alias)}\b\s*[:=\-\|\t]?\s*([<>]?\s*\d+(?:\.\d+)?)(?!\s*-\s*\d)"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            try:
                val = float(match.group(1).replace("<", "").replace(">", "").strip())
                if 0 <= val <= 10000:
                    return val
            except ValueError:
                continue
    return None


def _check_presence(text: str, keywords: list[str]) -> bool:
    pattern = rf"\b(?:{'|'.join(map(re.escape, keywords))})\b"
    return bool(re.search(pattern, text, flags=re.IGNORECASE))


def extract_clinical_entities(text: str) -> dict[str, list[str]]:
    """Classify clinical text into 5 core entity categories."""
    entities: dict[str, list[str]] = {
        "vitals": [],
        "labs": [],
        "diagnoses": [],
        "symptoms": [],
        "medications": [],
    }

    # Extract Vitals
    sbp = _extract_value(text, _LAB_ALIASES["systolic_bp"])
    dbp = _extract_value(text, _LAB_ALIASES["diastolic_bp"])
    if sbp is not None or dbp is not None:
        entities["vitals"].append(f"BP: {sbp or '?'}/{dbp or '?'} mmHg")

    hr = _extract_value(text, _LAB_ALIASES["heart_rate"])
    if hr is not None:
        entities["vitals"].append(f"Heart Rate: {hr:g} bpm")

    rr = _extract_value(text, _LAB_ALIASES["respiratory_rate"])
    if rr is not None:
        entities["vitals"].append(f"Resp Rate: {rr:g} /min")

    spo2 = _extract_value(text, _LAB_ALIASES["oxygen_saturation"])
    if spo2 is not None:
        entities["vitals"].append(f"SpO2: {spo2:g}%")

    temp = _extract_value(text, _LAB_ALIASES["temperature"])
    if temp is not None:
        entities["vitals"].append(f"Temperature: {temp:g} °C")

    # Extract All Known Labs
    lab_keys = [
        "creatinine", "bun", "potassium", "sodium", "chloride", "bicarbonate",
        "glucose", "calcium", "magnesium", "phosphate", "ast", "alt", "alk_phos",
        "total_protein", "albumin", "bilirubin", "hemoglobin", "hematocrit",
        "platelets", "wbc", "rbc", "inr", "pt", "ptt", "lactate", "ph",
        "troponin", "bnp", "crp", "esr", "d_dimer", "procalcitonin", "egfr", "tsh", "hba1c"
    ]
    
    label_map = {
        "creatinine": "Creatinine", "bun": "BUN", "potassium": "Potassium",
        "sodium": "Sodium", "chloride": "Chloride", "bicarbonate": "Bicarbonate",
        "glucose": "Glucose", "calcium": "Calcium", "magnesium": "Magnesium",
        "phosphate": "Phosphate", "ast": "AST", "alt": "ALT", "alk_phos": "Alk Phos",
        "total_protein": "Total Protein", "albumin": "Albumin", "bilirubin": "Bilirubin",
        "hemoglobin": "Hemoglobin", "hematocrit": "Hematocrit", "platelets": "Platelets",
        "wbc": "WBC", "rbc": "RBC", "inr": "INR", "pt": "PT", "ptt": "PTT",
        "lactate": "Lactate", "ph": "pH", "troponin": "Troponin", "bnp": "BNP",
        "crp": "CRP", "esr": "ESR", "d_dimer": "D-Dimer", "procalcitonin": "Procalcitonin",
        "egfr": "eGFR", "tsh": "TSH", "hba1c": "HbA1c"
    }

    for lab_key in lab_keys:
        aliases = _LAB_ALIASES.get(lab_key, [lab_key])
        val = _extract_value(text, aliases)
        if val is not None:
            label = label_map.get(lab_key, lab_key.capitalize())
            entities["labs"].append(f"{label}: {val:g}")

    # Extract Common Diagnoses
    diag_keywords = [
        "sepsis", "septic shock", "acute kidney injury", "aki", "pneumonia",
        "heart failure", "chf", "cirrhosis", "liver failure", "diabetic ketoacidosis", "dka",
        "copd", "asthma", "anemia", "hypertension", "diabetes"
    ]
    for kw in diag_keywords:
        if _check_presence(text, [kw]):
            entities["diagnoses"].append(kw.upper())

    # Extract Common Symptoms
    symptom_keywords = [
        "fever", "feverish", "shortness of breath", "dyspnea", "chest pain",
        "cough", "fatigue", "confusion", "altered mental status", "altered mentation",
        "nausea", "vomiting", "abdominal pain", "edema", "jaundice"
    ]
    for kw in symptom_keywords:
        if _check_presence(text, [kw]):
            entities["symptoms"].append(kw.title())

    # Extract Medications
    med_keywords = [
        "aspirin", "heparin", "warfarin", "furosemide", "lasix", "ceftriaxone",
        "vancomycin", "meropenem", "norepinephrine", "levophed", "insulin",
        "metformin", "lisinopril", "metoprolol", "atorvastatin"
    ]
    for kw in med_keywords:
        if _check_presence(text, [kw]):
            entities["medications"].append(kw.capitalize())

    return entities


def evaluate_clinical_anchors(patient_text: str) -> ClinicalAnchorAssessment:
    """Run full Clinical Rules Engine (Calculates qSOFA, CURB-65, NEWS2, Child-Pugh, Lab Anchors)."""
    values = {
        name: _extract_value(patient_text, aliases)
        for name, aliases in _LAB_ALIASES.items()
    }

    score = 0
    findings: list[str] = []
    clinical_scores: dict[str, dict[str, Any]] = {}

    def add(points: int, finding: str) -> None:
        nonlocal score
        score += points
        findings.append(f"{finding} (+{points})")

    # ── 1. qSOFA Score (Quick SOFA) ──────────────────────────────────────────
    qsofa_points = 0
    rr = values["respiratory_rate"]
    if rr is not None and rr >= 22:
        qsofa_points += 1
    
    sbp = values["systolic_bp"]
    if sbp is not None and sbp <= 100:
        qsofa_points += 1

    altered_ment = _check_presence(patient_text, ["confusion", "altered mentation", "altered mental status", "gcs < 15", "lethargic"])
    if altered_ment:
        qsofa_points += 1

    if rr is not None or sbp is not None or altered_ment:
        qsofa_risk = "High Sepsis Risk (≥2)" if qsofa_points >= 2 else "Low-Moderate Sepsis Risk"
        clinical_scores["qSOFA"] = {
            "score": qsofa_points,
            "max_score": 3,
            "risk": qsofa_risk,
        }
        if qsofa_points >= 2:
            add(2, f"qSOFA score {qsofa_points}/3 indicates high sepsis risk")

    # ── 2. CURB-65 Score (Pneumonia Severity) ─────────────────────────────────
    curb_points = 0
    if altered_ment:
        curb_points += 1
    bun = values["bun"]
    if bun is not None and bun > 19:
        curb_points += 1
    if rr is not None and rr >= 30:
        curb_points += 1
    dbp = values["diastolic_bp"]
    if (sbp is not None and sbp < 90) or (dbp is not None and dbp <= 60):
        curb_points += 1
    age = values["age"]
    if age is not None and age >= 65:
        curb_points += 1

    if curb_points > 0:
        curb_risk = "High Mortality Risk (3-5)" if curb_points >= 3 else ("Moderate Risk (2)" if curb_points == 2 else "Low Risk (0-1)")
        clinical_scores["CURB65"] = {
            "score": curb_points,
            "max_score": 5,
            "risk": curb_risk,
        }
        if curb_points >= 3:
            add(2, f"CURB-65 score {curb_points}/5 suggests severe pneumonia")

    # ── 3. NEWS2 Score (National Early Warning Score 2) ────────────────────────
    news2_points = 0
    if rr is not None:
        if rr <= 8 or rr >= 25: news2_points += 3
        elif rr >= 21: news2_points += 2
        elif rr <= 11 or rr >= 12: news2_points += 1

    spo2 = values["oxygen_saturation"]
    if spo2 is not None:
        if spo2 <= 91: news2_points += 3
        elif spo2 <= 93: news2_points += 2
        elif spo2 <= 95: news2_points += 1

    if sbp is not None:
        if sbp <= 90: news2_points += 3
        elif sbp <= 100: news2_points += 2
        elif sbp <= 110: news2_points += 1

    hr = values["heart_rate"]
    if hr is not None:
        if hr <= 40 or hr >= 131: news2_points += 3
        elif hr >= 111: news2_points += 2
        elif hr <= 50 or hr >= 91: news2_points += 1

    temp = values["temperature"]
    if temp is not None:
        if temp <= 35.0: news2_points += 3
        elif temp >= 39.1: news2_points += 2
        elif temp <= 36.0 or temp >= 38.1: news2_points += 1

    if altered_ment:
        news2_points += 3

    if news2_points > 0:
        news2_risk = "High Clinical Risk (≥7)" if news2_points >= 7 else ("Medium Risk (5-6)" if news2_points >= 5 else "Low Risk (1-4)")
        clinical_scores["NEWS2"] = {
            "score": news2_points,
            "max_score": 20,
            "risk": news2_risk,
        }
        if news2_points >= 7:
            add(2, f"NEWS2 score {news2_points}/20 indicates high clinical deterioration risk")

    # ── 4. Child-Pugh Score (Hepatic Disease) ──────────────────────────────────
    bili = values["bilirubin"]
    alb = values["albumin"]
    inr = values["inr"]
    if bili is not None or alb is not None or inr is not None:
        cp_points = 0
        if bili is not None:
            cp_points += 3 if bili > 3.0 else (2 if bili >= 2.0 else 1)
        if alb is not None:
            cp_points += 3 if alb < 2.8 else (2 if alb <= 3.5 else 1)
        if inr is not None:
            cp_points += 3 if inr > 2.3 else (2 if inr >= 1.7 else 1)
        
        ascites = _check_presence(patient_text, ["ascites", "fluid in abdomen"])
        cp_points += 2 if ascites else 1
        
        cp_class = "Class C (Severe)" if cp_points >= 10 else ("Class B (Moderate)" if cp_points >= 7 else "Class A (Mild)")
        clinical_scores["ChildPugh"] = {
            "score": cp_points,
            "max_score": 15,
            "risk": cp_class,
        }
        if cp_points >= 10:
            add(2, f"Child-Pugh score {cp_points} indicates severe liver dysfunction ({cp_class})")

    # ── 5. Individual Lab Threshold Anchors ─────────────────────────────────────
    creatinine = values["creatinine"]
    if creatinine is not None:
        if creatinine > 5: add(3, f"Creatinine {creatinine:g} suggests severe kidney injury")
        elif creatinine >= 2: add(1, f"Creatinine {creatinine:g} is moderately elevated")

    potassium = values["potassium"]
    if potassium is not None:
        if potassium > 6: add(2, f"Potassium {potassium:g} is dangerous hyperkalemia")
        elif potassium >= 5.5: add(1, f"Potassium {potassium:g} is mild-moderate hyperkalemia")

    hemoglobin = values["hemoglobin"]
    if hemoglobin is not None:
        if hemoglobin < 6: add(2, f"Hemoglobin {hemoglobin:g} indicates severe anemia")
        elif hemoglobin < 8: add(1, f"Hemoglobin {hemoglobin:g} indicates significant anemia")

    platelets = values["platelets"]
    if platelets is not None:
        if platelets < 20000: add(2, f"Platelets {platelets:g} indicate severe thrombocytopenia")
        elif platelets < 50000: add(1, f"Platelets {platelets:g} indicate thrombocytopenia")

    lactate = values["lactate"]
    if lactate is not None:
        if lactate >= 4: add(2, f"Lactate {lactate:g} indicates high-risk hypoperfusion")
        elif lactate >= 2: add(1, f"Lactate {lactate:g} is elevated")

    ph = values["ph"]
    if ph is not None:
        if ph < 7.2: add(2, f"pH {ph:g} indicates severe acidemia")
        elif ph < 7.35: add(2, f"pH {ph:g} indicates mild-moderate acidemia")

    troponin = values["troponin"]
    if troponin is not None and troponin > 0.04:
        add(1, f"Troponin {troponin:g} suggests myocardial injury")

    score = min(score, 10)
    level = "High" if score >= 7 else ("Moderate" if score >= 4 else "Low")
    entities = extract_clinical_entities(patient_text)

    return ClinicalAnchorAssessment(
        score=score,
        level=level,
        clinical_scores=clinical_scores,
        extracted_entities=entities,
        findings=findings,
    )
