# app/schemas/clinical_data.py
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class VitalSigns(BaseModel):
    respiratory_rate: Optional[int] = Field(default=None, description="Breath count per minute")
    spo2: Optional[int] = Field(default=None, description="Oxygen saturation %")
    on_supplemental_oxygen: Optional[bool] = Field(default=None, description="Is patient on supplemental O2")
    systolic_bp: Optional[int] = Field(default=None, description="Systolic blood pressure mmHg")
    diastolic_bp: Optional[int] = Field(default=None, description="Diastolic blood pressure mmHg")
    heart_rate: Optional[int] = Field(default=None, description="Heart rate / pulse bpm")
    consciousness: Optional[str] = Field(default=None, description="Level of consciousness: Alert, Voice, Pain, Unresponsive, or Altered. None when not documented.")
    temperature: Optional[float] = Field(default=None, description="Body temperature in Celsius")
    recorded_at: Optional[datetime] = None


class LabValues(BaseModel):
    bun: Optional[float] = Field(default=None, description="Blood Urea Nitrogen in mg/dL")
    creatinine: Optional[float] = Field(default=None, description="Serum Creatinine in mg/dL")
    bilirubin: Optional[float] = Field(default=None, description="Total Bilirubin in mg/dL")
    albumin: Optional[float] = Field(default=None, description="Serum Albumin in g/dL")
    inr: Optional[float] = Field(default=None, description="International Normalized Ratio")
    lactate: Optional[float] = Field(default=None, description="Blood Lactate in mmol/L")
    platelets: Optional[float] = Field(default=None, description="Platelet count per mcL or x10^3/mcL")
    wbc: Optional[float] = Field(default=None, description="White blood cells count x10^3/mcL")
    hemoglobin: Optional[float] = Field(default=None, description="Hemoglobin in g/dL")
    potassium: Optional[float] = Field(default=None, description="Potassium in mEq/L or mmol/L")
    ph: Optional[float] = Field(default=None, description="Arterial blood pH")


class ExtractedRecord(BaseModel):
    patient_ref: str = Field(default="deidentified_patient", description="De-identified patient reference code")
    age: Optional[int] = Field(default=None, description="Patient age in years")
    vitals: VitalSigns = Field(default_factory=VitalSigns)
    labs: LabValues = Field(default_factory=LabValues)
    diagnoses: list[str] = Field(default_factory=list)
    symptoms: list[str] = Field(default_factory=list)
    medications: list[str] = Field(default_factory=list)
    ascites_present: Optional[bool] = Field(default=None, description="Ascites present (for Child-Pugh score)")
    ascites_severity: Optional[Literal["mild", "moderate", "severe"]] = Field(default=None, description="Ascites grade when present (for Child-Pugh score)")
    encephalopathy_present: Optional[bool] = Field(default=None, description="Encephalopathy present (for Child-Pugh score)")
    encephalopathy_grade: Optional[int] = Field(default=None, ge=1, le=4, description="West Haven encephalopathy grade 1-4 when present")
    source_document_id: str = Field(default="doc_001")
    extraction_confidence: Optional[float] = Field(default=1.0)


# Unit Normalization Helpers
def normalize_temperature(val: float, unit: str = "") -> float:
    """Return Celsius. Converts when the unit says Fahrenheit, or when no unit is given and the value is > 45."""
    u = unit.lower().strip().lstrip("°").rstrip(".,")
    if u in ("f", "fahrenheit", "degf", "deg f") or (u not in ("c", "celsius", "degc") and val > 45.0):
        return round((val - 32.0) * 5.0 / 9.0, 1)
    return round(val, 1)


def normalize_bun(val: float, unit: str = "mg/dL") -> float:
    """Return BUN in mg/dL. BUN in mmol/L x 2.8 = mg/dL."""
    if "mmol" in unit.lower():
        return round(val * 2.8, 1)
    return val


def urea_to_bun(val: float, unit: str) -> Optional[float]:
    """
    Convert a serum urea result to BUN in mg/dL.
    Urea mmol/L x 2.8 = BUN mg/dL; urea mg/dL / 2.14 = BUN mg/dL.
    Returns None when the unit is not stated, since the two scales overlap.
    """
    u = unit.lower()
    if "mmol" in u:
        return round(val * 2.8, 1)
    if "mg" in u:
        return round(val / 2.14, 1)
    return None


def normalize_creatinine(val: float, unit: str = "") -> float:
    """Return creatinine in mg/dL (umol/L / 88.4)."""
    if "mol" in unit.lower():
        return round(val / 88.4, 2)
    return val


def normalize_bilirubin(val: float, unit: str = "") -> float:
    """Return bilirubin in mg/dL (umol/L / 17.1)."""
    if "mol" in unit.lower():
        return round(val / 17.1, 2)
    return val


def normalize_albumin(val: float, unit: str = "") -> float:
    """Return albumin in g/dL (g/L / 10)."""
    u = unit.lower().replace(" ", "")
    if u.startswith("g/l"):
        return round(val / 10.0, 2)
    return val
