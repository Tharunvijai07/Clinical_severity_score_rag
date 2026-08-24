# app/rag/ingest_specialty_pdf.py
from datetime import date
from typing import Optional
from app.rag.schema import SourceDocument
from app.rag.ingest import ingest_pdf, ingest_text_file
from utils.logger import get_logger

logger = get_logger(__name__)


def ingest_specialty_guideline(
    file_path: str,
    source_org: str,  # e.g. "IDSA", "ATS", "AASLD", "KDIGO", "ACC/AHA"
    title: str,
    publication_date: date,
    guideline_id: str,
    source_url: str,
    license: str = "Public Clinical Practice Guideline",
    version: Optional[str] = "1.0",
) -> int:
    """
    Ingest a specialty society clinical practice guideline PDF/text with full provenance.
    """
    source_meta = SourceDocument(
        source_org=source_org,
        title=title,
        publication_date=publication_date,
        version_or_edition=version,
        url=source_url,
        license=license,
        retrieved_at=date.today(),
        document_id=f"{source_org}_{guideline_id}",
    )

    if file_path.lower().endswith(".pdf"):
        return ingest_pdf(file_path, source_meta)
    return ingest_text_file(file_path, source_meta)
