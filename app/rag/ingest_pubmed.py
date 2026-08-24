# app/rag/ingest_pubmed.py
from datetime import date
from typing import Optional
from app.rag.schema import SourceDocument
from app.rag.ingest import ingest_text_file
from utils.logger import get_logger

logger = get_logger(__name__)


def ingest_pubmed_article(
    file_path: str,
    pmid_or_pmcid: str,
    title: str,
    publication_date: date,
    article_license: str = "PMC Open Access Subset",
) -> int:
    """
    Ingest PubMed Central / NCBI article text with PMID/PMCID provenance.
    """
    is_pmc = pmid_or_pmcid.upper().startswith("PMC")
    url = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmid_or_pmcid}/" if is_pmc else f"https://pubmed.ncbi.nlm.nih.gov/{pmid_or_pmcid}/"

    source_meta = SourceDocument(
        source_org="PubMed/PMC",
        title=title,
        publication_date=publication_date,
        version_or_edition=None,
        url=url,
        license=article_license,
        retrieved_at=date.today(),
        document_id=f"PUBMED_{pmid_or_pmcid}",
    )

    return ingest_text_file(file_path, source_meta)
