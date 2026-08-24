# app/rag/ingest_who.py
from datetime import date
from typing import Optional
from app.rag.schema import SourceDocument
from app.rag.ingest import ingest_pdf, ingest_text_file
from utils.logger import get_logger

logger = get_logger(__name__)


def ingest_who_guideline(
    file_path: str,
    title: str,
    iris_handle: str,
    publication_date: date,
    version_or_edition: Optional[str] = "1.0",
) -> int:
    """
    Ingest World Health Organization (WHO) official guideline document with IRIS handle provenance.
    """
    source_meta = SourceDocument(
        source_org="WHO",
        title=title,
        publication_date=publication_date,
        version_or_edition=version_or_edition,
        url=f"https://iris.who.int/handle/{iris_handle}",
        license="CC BY-NC-SA 3.0 IGO",
        retrieved_at=date.today(),
        document_id=f"WHO_IRIS_{iris_handle.replace('/', '_')}",
    )

    if file_path.lower().endswith(".pdf"):
        return ingest_pdf(file_path, source_meta)
    return ingest_text_file(file_path, source_meta)
