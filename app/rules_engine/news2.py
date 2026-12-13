from app.rules_engine.base import ClinicalRule, RuleResult
from app.schemas.clinical_data import ExtractedRecord


class NEWS2(ClinicalRule):
    """
    RCP National Early Warning Score 2 (SpO2 scale 1).

    Bands: 0-4 low, a 3 in any single parameter "low-medium" (urgent ward review),
    5-6 medium, >=7 high.
    """
    name = "NEWS2"
    version = "1.1.0"

    # Highest points each parameter can contribute, used to bound missing inputs.
    _MAX_POINTS = {
        "respiratory_rate": 3,
        "spo2": 3,
        "on_supplemental_oxygen": 2,
        "systolic_bp": 3,
        "heart_rate": 3,
        "consciousness": 3,
        "temperature": 3,
    }

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # NEWS2 is validated for adults (>= 16)
        if record.age is not None and record.age < 16:
            return False
        return True

    def compute(self, record: ExtractedRecord) -> RuleResult:
        v = record.vitals
        missing: list[str] = []
        points: dict[str, int] = {}

        def add(value, field_name, scorer):
            if value is None:
                missing.append(field_name)
                return
            points[field_name] = scorer(value)

        add(v.respiratory_rate, "respiratory_rate", self._score_rr)
        add(v.spo2, "spo2", self._score_spo2)
        add(v.on_supplemental_oxygen, "on_supplemental_oxygen", lambda on_o2: 2 if on_o2 else 0)
        add(v.systolic_bp, "systolic_bp", self._score_sbp)
        add(v.heart_rate, "heart_rate", self._score_hr)
        add(v.consciousness, "consciousness", self._score_consciousness)
        add(v.temperature, "temperature", self._score_temp)

        known = sum(points.values())
        known_red = any(p == 3 for p in points.values())
        low = known
        high = known + sum(self._MAX_POINTS[m] for m in missing)
        # A missing parameter that can score 3 could itself be a red score.
        high_red = known_red or any(self._MAX_POINTS[m] == 3 for m in missing)

        band_low = self._band(low, known_red)
        band_high = self._band(high, high_red)

        flags = ["single_parameter_score_3"] if known_red else []
        if band_low != band_high:
            score, band = None, "indeterminate"
        else:
            band = band_low
            score = low if not missing else None

        return RuleResult(
            rule_name=self.name,
            score=score,
            max_score=20,
            risk_band=band,
            missing_inputs=missing,
            inputs_used=v.model_dump(mode="json"),
            applicable=True,
            possible_score_range=(low, high),
            flags=flags,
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
        return 0 if level.strip().lower() == "alert" else 3

    @staticmethod
    def _score_temp(temp: float) -> int:
        if temp <= 35.0: return 3
        if temp <= 36.0: return 1
        if temp <= 38.0: return 0
        if temp <= 39.0: return 1
        return 2

    @staticmethod
    def _band(score: int, has_red_score: bool) -> str:
        if score >= 7: return "high"
        if score >= 5: return "medium"
        if has_red_score: return "low-medium"
        return "low"
