# app/schemas/clinical_data.py
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class VitalSigns(BaseModel):
    respiratory_rate: Optional[int] = Field(default=None, description="Breath count per minute")
    spo2: Optional[int] = Field(default=None, description="Oxygen saturation %")
    on_supplemental_oxygen: Optional[bool] = Field(default=None, description="Is patient on supplemental O2")
    systolic_bp: Optional[int] = Field(default=None, description="Systolic blood pressure mmHg")
    diastolic_bp: Optional[int] = Field(default=None, description="Diastolic blood pressure mmHg")
    heart_rate: Optional[int] = Field(default=None, description="Heart rate / pulse bpm")
    consciousness: Optional[str] = Field(default="Alert", description="Level of consciousness: Alert, Voice, Pain, Unresponsive, or Altered")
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
    encephalopathy_present: Optional[bool] = Field(default=None, description="Encephalopathy present (for Child-Pugh score)")
    source_document_id: str = Field(default="doc_001")
    extraction_confidence: Optional[float] = Field(default=1.0)


# Unit Normalization Helpers
def normalize_temperature(val: float) -> float:
    """Convert Fahrenheit to Celsius if value appears to be in °F (> 45)."""
    if val > 45.0:
        return round((val - 32.0) * 5.0 / 9.0, 1)
    return round(val, 1)


def normalize_bun(val: float, unit: str = "mg/dL") -> float:
    """Convert mmol/L to mg/dL if specified (multiplier ~2.8)."""
    if "mmol" in unit.lower():
        return round(val * 2.8, 1)
    return val
