from app.rules_engine.applicability import INFECTION_TERMS, mentions_any
from app.rules_engine.base import ClinicalRule, RuleResult, resolve_band
from app.schemas.clinical_data import ExtractedRecord


class QSOFA(ClinicalRule):
    name = "qSOFA"
    version = "1.1.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # qSOFA is defined for patients with suspected infection (Sepsis-3).
        if mentions_any(record, INFECTION_TERMS):
            return True
        temp = record.vitals.temperature
        return temp is not None and (temp > 38.0 or temp < 36.0)

    def compute(self, record: ExtractedRecord) -> RuleResult:
        v = record.vitals
        missing = []
        score = 0

        # Respiratory rate >= 22
        if v.respiratory_rate is None:
            missing.append("respiratory_rate")
        elif v.respiratory_rate >= 22:
            score += 1

        # Systolic BP <= 100
        if v.systolic_bp is None:
            missing.append("systolic_bp")
        elif v.systolic_bp <= 100:
            score += 1

        # Altered mentation
        if v.consciousness is None:
            missing.append("consciousness")
        elif v.consciousness.strip().lower() != "alert":
            score += 1

        final_score, band, score_range = resolve_band(
            score, 0, len(missing), lambda s: "high" if s >= 2 else "low"
        )

        return RuleResult(
            rule_name=self.name,
            score=final_score,
            max_score=3,
            risk_band=band,
            missing_inputs=missing,
            inputs_used={"respiratory_rate": v.respiratory_rate, "systolic_bp": v.systolic_bp, "consciousness": v.consciousness},
            applicable=True,
            possible_score_range=score_range,
            version=self.version,
        )
