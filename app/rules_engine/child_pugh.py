# app/rules_engine/child_pugh.py
from app.rules_engine.base import ClinicalRule, RuleResult
from app.schemas.clinical_data import ExtractedRecord


class ChildPugh(ClinicalRule):
    name = "Child-Pugh"
    version = "1.0.0"

    def is_applicable(self, record: ExtractedRecord) -> bool:
        # Applicable if liver labs (bilirubin/albumin/INR) are present or hepatic diagnoses are listed
        has_labs = any(
            x is not None
            for x in (record.labs.bilirubin, record.labs.albumin, record.labs.inr)
        )
        has_liver_dx = any(
            dx.lower() in ("cirrhosis", "liver failure", "hepatitis", "hepatic encephalopathy")
            for dx in record.diagnoses
        )
        return has_labs or has_liver_dx or record.ascites_present is not None

    def compute(self, record: ExtractedRecord) -> RuleResult:
        l = record.labs
        v = record.vitals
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

        # Ascites
        if record.ascites_present is True:
            score += 2
        elif record.ascites_present is False:
            score += 1
        else:
            # Check symptoms
            if any("ascites" in s.lower() for s in record.symptoms):
                score += 2
            else:
                score += 1  # Default to none if not documented

        # Encephalopathy
        if record.encephalopathy_present is True:
            score += 2
        elif v.consciousness and v.consciousness.lower() in ("pain", "unresponsive"):
            score += 3
        elif v.consciousness and v.consciousness.lower() in ("voice", "altered"):
            score += 2
        else:
            score += 1  # Default to none/Alert

        is_indeterminate = len(missing) >= 2

        if score >= 10:
            band = "high"  # Class C
        elif score >= 7:
            band = "medium"  # Class B
        else:
            band = "low"  # Class A

        return RuleResult(
            rule_name=self.name,
            score=score if not is_indeterminate else None,
            max_score=15,
            risk_band=band if not is_indeterminate else "indeterminate",
            missing_inputs=missing,
            inputs_used={
                "bilirubin": l.bilirubin,
                "albumin": l.albumin,
                "inr": l.inr,
                "ascites_present": record.ascites_present,
                "encephalopathy_present": record.encephalopathy_present,
            },
            applicable=True,
            version=self.version,
        )
