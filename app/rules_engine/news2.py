# app/rules_engine/news2.py
from app.rules_engine.base import ClinicalRule, RuleResult
from app.schemas.clinical_data import ExtractedRecord


class NEWS2(ClinicalRule):
    name = "NEWS2"
    version = "1.0.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # Generally applicable to adult inpatients/triage
        if record.age is not None and record.age < 16:
            return False
        return True

    def compute(self, record: ExtractedRecord) -> RuleResult:
        v = record.vitals
        missing = []
        score = 0

        def add(value, field_name, scorer):
            nonlocal score
            if value is None:
                missing.append(field_name)
                return
            score += scorer(value)

        add(v.respiratory_rate, "respiratory_rate", self._score_rr)
        add(v.spo2, "spo2", self._score_spo2)
        add(v.systolic_bp, "systolic_bp", self._score_sbp)
        add(v.heart_rate, "heart_rate", self._score_hr)
        add(v.consciousness, "consciousness", self._score_consciousness)
        add(v.temperature, "temperature", self._score_temp)

        if v.on_supplemental_oxygen:
            score += 2

        band = self._band(score)
        is_indeterminate = len(missing) >= 3

        return RuleResult(
            rule_name=self.name,
            score=score if not is_indeterminate else None,
            max_score=20,
            risk_band=band if not is_indeterminate else "indeterminate",
            missing_inputs=missing,
            inputs_used=v.model_dump(),
            applicable=True,
            version=self.version,
        )

    @staticmethod
    def _score_rr(rr: int) -> int:
        if rr <= 8: return 3
        if rr <= 11: return 1
        if rr <= 20: return 0
        if rr <= 24: return 2
        return 3

    @staticmethod
    def _score_spo2(spo2: int) -> int:
        if spo2 <= 91: return 3
        if spo2 <= 93: return 2
        if spo2 <= 95: return 1
        return 0

    @staticmethod
    def _score_sbp(sbp: int) -> int:
        if sbp <= 90: return 3
        if sbp <= 100: return 2
        if sbp <= 110: return 1
        if sbp <= 219: return 0
        return 3

    @staticmethod
    def _score_hr(hr: int) -> int:
        if hr <= 40: return 3
        if hr <= 50: return 1
        if hr <= 90: return 0
        if hr <= 110: return 1
        if hr <= 130: return 2
        return 3

    @staticmethod
    def _score_consciousness(level: str) -> int:
        if not level or level.lower() == "alert":
            return 0
        return 3

    @staticmethod
    def _score_temp(temp: float) -> int:
        if temp <= 35.0: return 3
        if temp <= 36.0: return 1
        if temp <= 38.0: return 0
        if temp <= 39.0: return 1
        return 2

    @staticmethod
    def _band(score: int) -> str:
        if score >= 7: return "high"
        if score >= 5: return "medium"
        return "low"
