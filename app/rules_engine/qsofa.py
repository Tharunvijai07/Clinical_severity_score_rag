# app/rules_engine/qsofa.py
from app.rules_engine.base import ClinicalRule, RuleResult
from app.schemas.clinical_data import ExtractedRecord


class QSOFA(ClinicalRule):
    name = "qSOFA"
    version = "1.0.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # qSOFA is used for patients with suspected infection/sepsis
        return True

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

        # Consciousness != "Alert"
        if v.consciousness is None:
            missing.append("consciousness")
        elif v.consciousness.lower() != "alert":
            score += 1

        is_indeterminate = len(missing) >= 2
        risk = "high" if score >= 2 else "low"

        return RuleResult(
            rule_name=self.name,
            score=score if not is_indeterminate else None,
            max_score=3,
            risk_band=risk if not is_indeterminate else "indeterminate",
            missing_inputs=missing,
            inputs_used={"respiratory_rate": v.respiratory_rate, "systolic_bp": v.systolic_bp, "consciousness": v.consciousness},
            applicable=True,
            version=self.version,
        )
