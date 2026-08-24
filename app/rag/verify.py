# app/rag/verify.py
import hashlib
from datetime import date, timedelta
from typing import Optional
from urllib.parse import urlparse
from app.rag.schema import SourceDocument, GuidelineChunk
from utils.logger import get_logger

logger = get_logger(__name__)

_SEEN_CHUNK_HASHES: set[str] = set()


class VerificationError(Exception):
    """Raised when a SourceDocument or GuidelineChunk fails provenance verification gate."""
    pass


def verify_source_document(meta: SourceDocument, max_age_years: int = 5) -> list[str]:
    """
    Verification gate for SourceDocument prior to indexing.

    Returns list of warning messages if non-fatal issues (e.g. older document date) are found.
    Raises VerificationError on fatal compliance failures.
    """
    warnings: list[str] = []

    # 1. Source Resolves (Valid URL structure)
    parsed = urlparse(meta.url)
    if not parsed.scheme or not parsed.netloc:
        raise VerificationError(f"Source URL '{meta.url}' is invalid or does not resolve to an authoritative domain.")

    # 2. License Compatibility
    if not meta.license or not meta.license.strip():
        raise VerificationError(f"Document ID '{meta.document_id}' lacks mandatory explicit licensing metadata.")

    # 3. Authoritative Source Organization
    if not meta.source_org or meta.source_org.lower() in ("llm", "web", "blog", "forum", "unknown"):
        raise VerificationError(f"Document ID '{meta.document_id}' source_org '{meta.source_org}' is not an authoritative clinical entity.")

    # 4. Date Sanity Check
    cutoff = date.today() - timedelta(days=max_age_years * 365)
    if meta.publication_date < cutoff:
        msg = f"Document '{meta.title}' (ID: {meta.document_id}) published on {meta.publication_date} is older than {max_age_years} years. Verify it has not been superseded."
        logger.warning(msg)
        warnings.append(msg)

    logger.info(f"Verification gate passed for SourceDocument: {meta.document_id} ({len(warnings)} warnings)")
    return warnings


def verify_chunk(chunk: GuidelineChunk) -> bool:
    """
    Verify GuidelineChunk content text and check for duplicate text content.

    Returns True if chunk is new and valid, False if duplicate content is detected.
    """
    if not chunk.text or len(chunk.text.strip()) < 20:
        raise VerificationError(f"Chunk ID '{chunk.chunk_id}' has empty or trivially short text.")

    text_hash = hashlib.sha256(chunk.text.strip().encode("utf-8")).hexdigest()
    if text_hash in _SEEN_CHUNK_HASHES:
        logger.warning(f"Duplicate chunk text detected for chunk ID '{chunk.chunk_id}'. Skipping duplicate.")
        return False

    _SEEN_CHUNK_HASHES.add(text_hash)
    return True
