"""Shared helpers for deciding which clinical scores apply to a record."""
from app.schemas.clinical_data import ExtractedRecord

INFECTION_TERMS = (
    "sepsis", "septic", "infection", "pneumonia", "uti", "urinary tract infection",
    "cellulitis", "meningitis", "pyelonephritis", "bacteremia", "bacteraemia",
    "fever", "feverish", "febrile", "lrti", "chest infection",
)

RESPIRATORY_INFECTION_TERMS = (
    "pneumonia", "lrti", "lower respiratory tract infection", "chest infection",
    "community-acquired pneumonia", "cap",
)

LIVER_TERMS = (
    "cirrhosis", "liver failure", "liver disease", "hepatic", "hepatitis",
    "portal hypertension", "varices", "nafld", "nash", "masld",
)


def record_terms(record: ExtractedRecord) -> list[str]:
    return [t.lower() for t in (record.diagnoses + record.symptoms)]


def mentions_any(record: ExtractedRecord, terms: tuple[str, ...]) -> bool:
    """True when any diagnosis/symptom contains one of the terms as a whole word or phrase."""
    for item in record_terms(record):
        words = item.replace("-", " ").split()
        for term in terms:
            if " " in term or "-" in term:
                if term.replace("-", " ") in " ".join(words):
                    return True
            elif term in words or item == term:
                return True
    return False
