# app/rules_engine/curb65.py
from app.rules_engine.base import ClinicalRule, RuleResult
from app.schemas.clinical_data import ExtractedRecord


class CURB65(ClinicalRule):
    name = "CURB-65"
    version = "1.0.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # Applicable for pneumonia / respiratory infections
        return True

    def compute(self, record: ExtractedRecord) -> RuleResult:
        v = record.vitals
        l = record.labs
        missing = []
        score = 0

        # Confusion
        has_confusion = False
        if v.consciousness and v.consciousness.lower() != "alert":
            has_confusion = True
        elif any("confusion" in sym.lower() or "altered" in sym.lower() for sym in record.symptoms):
            has_confusion = True

        if v.consciousness is None and not record.symptoms:
            missing.append("confusion")
        elif has_confusion:
            score += 1

        # BUN > 19 mg/dL
        if l.bun is None:
            missing.append("bun")
        elif l.bun > 19.0:
            score += 1

        # Respiratory rate >= 30
        if v.respiratory_rate is None:
            missing.append("respiratory_rate")
        elif v.respiratory_rate >= 30:
            score += 1

        # Blood Pressure SBP < 90 or DBP <= 60
        if v.systolic_bp is None and v.diastolic_bp is None:
            missing.append("blood_pressure")
        elif (v.systolic_bp is not None and v.systolic_bp < 90) or (v.diastolic_bp is not None and v.diastolic_bp <= 60):
            score += 1

        # Age >= 65
        if record.age is None:
            missing.append("age")
        elif record.age >= 65:
            score += 1

        is_indeterminate = len(missing) >= 3

        if score >= 3:
            band = "high"
        elif score == 2:
            band = "medium"
        else:
            band = "low"

        return RuleResult(
            rule_name=self.name,
            score=score if not is_indeterminate else None,
            max_score=5,
            risk_band=band if not is_indeterminate else "indeterminate",
            missing_inputs=missing,
            inputs_used={
                "confusion": has_confusion,
                "bun": l.bun,
                "respiratory_rate": v.respiratory_rate,
                "systolic_bp": v.systolic_bp,
                "diastolic_bp": v.diastolic_bp,
                "age": record.age,
            },
            applicable=True,
            version=self.version,
        )
