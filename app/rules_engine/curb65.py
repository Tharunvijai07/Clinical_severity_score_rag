from app.rules_engine.applicability import RESPIRATORY_INFECTION_TERMS, mentions_any
from app.rules_engine.base import ClinicalRule, RuleResult, resolve_band
from app.schemas.clinical_data import ExtractedRecord

_CONFUSION_TERMS = ("confusion", "confused", "altered mental", "altered mentation", "disorient", "delirium")


class CURB65(ClinicalRule):
    name = "CURB-65"
    version = "1.1.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # CURB-65 is validated for community-acquired pneumonia only.
        return mentions_any(record, RESPIRATORY_INFECTION_TERMS)

    def compute(self, record: ExtractedRecord) -> RuleResult:
        v = record.vitals
        l = record.labs
        missing = []
        score = 0

        # Confusion: from documented consciousness, else from a (non-negated) symptom.
        has_confusion = None
        if v.consciousness is not None:
            has_confusion = v.consciousness.strip().lower() != "alert"
        elif any(term in sym.lower() for sym in record.symptoms for term in _CONFUSION_TERMS):
            has_confusion = True

        if has_confusion is None:
            missing.append("confusion")
        elif has_confusion:
            score += 1

        # Urea > 7 mmol/L (BUN > 19 mg/dL)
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
        low_bp = (v.systolic_bp is not None and v.systolic_bp < 90) or (
            v.diastolic_bp is not None and v.diastolic_bp <= 60
        )
        if low_bp:
            score += 1
        elif v.systolic_bp is None or v.diastolic_bp is None:
            # One normal reading cannot rule out the criterion when the other is missing.
            missing.append("blood_pressure")

        # Age >= 65
        if record.age is None:
            missing.append("age")
        elif record.age >= 65:
            score += 1

        final_score, band, score_range = resolve_band(score, 0, len(missing), self._band)

        return RuleResult(
            rule_name=self.name,
            score=final_score,
            max_score=5,
            risk_band=band,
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
            possible_score_range=score_range,
            version=self.version,
        )

    @staticmethod
    def _band(score: float) -> str:
        if score >= 3:
            return "high"
        if score == 2:
            return "medium"
        return "low"
