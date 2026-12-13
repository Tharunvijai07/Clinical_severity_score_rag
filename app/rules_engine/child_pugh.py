from app.rules_engine.applicability import LIVER_TERMS, mentions_any
from app.rules_engine.base import ClinicalRule, RuleResult, resolve_band
from app.schemas.clinical_data import ExtractedRecord


class ChildPugh(ClinicalRule):
    name = "Child-Pugh"
    version = "1.1.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # Child-Pugh grades chronic liver disease. Albumin or bilirubin alone are routine
        # labs, so they do not make it applicable; a liver diagnosis, a documented liver
        # complication, or a full bilirubin + albumin + INR panel does.
        if mentions_any(record, LIVER_TERMS):
            return True
        if record.ascites_present or record.encephalopathy_present:
            return True
        l = record.labs
        return all(x is not None for x in (l.bilirubin, l.albumin, l.inr))

    def compute(self, record: ExtractedRecord) -> RuleResult:
        l = record.labs
        missing = []
        score = 0

        # Bilirubin (mg/dL)
        if l.bilirubin is None:
            missing.append("bilirubin")
        elif l.bilirubin > 3.0:
            score += 3
        elif l.bilirubin >= 2.0:
            score += 2
        else:
            score += 1

        # Albumin (g/dL)
        if l.albumin is None:
            missing.append("albumin")
        elif l.albumin < 2.8:
            score += 3
        elif l.albumin <= 3.5:
            score += 2
        else:
            score += 1

        # INR
        if l.inr is None:
            missing.append("inr")
        elif l.inr > 2.3:
            score += 3
        elif l.inr >= 1.7:
            score += 2
        else:
            score += 1

        # Ascites: none 1, mild 2, moderate-severe 3
        if record.ascites_present is None:
            missing.append("ascites")
        elif not record.ascites_present:
            score += 1
        elif record.ascites_severity in ("moderate", "severe"):
            score += 3
        else:
            score += 2  # present, mild or grade not documented

        # Hepatic encephalopathy: none 1, grade 1-2: 2, grade 3-4: 3.
        # Taken only from documented encephalopathy, never inferred from the general
        # consciousness level (confusion from sepsis is not hepatic encephalopathy).
        if record.encephalopathy_present is None:
            missing.append("encephalopathy")
        elif not record.encephalopathy_present:
            score += 1
        elif record.encephalopathy_grade is not None and record.encephalopathy_grade >= 3:
            score += 3
        else:
            score += 2

        # Each missing criterion scores between 1 and 3 points.
        final_score, band, score_range = resolve_band(
            score, len(missing) * 1, len(missing) * 3, self._band
        )

        return RuleResult(
            rule_name=self.name,
            score=final_score,
            max_score=15,
            risk_band=band,
            missing_inputs=missing,
            inputs_used={
                "bilirubin": l.bilirubin,
                "albumin": l.albumin,
                "inr": l.inr,
                "ascites_present": record.ascites_present,
                "ascites_severity": record.ascites_severity,
                "encephalopathy_present": record.encephalopathy_present,
                "encephalopathy_grade": record.encephalopathy_grade,
            },
            applicable=True,
            possible_score_range=score_range,
            version=self.version,
        )

    @staticmethod
    def _band(score: float) -> str:
        if score >= 10:
            return "high"  # Class C
        if score >= 7:
            return "medium"  # Class B
        return "low"  # Class A
