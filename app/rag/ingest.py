# app/rag/ingest.py
import re
from pathlib import Path
from typing import Optional
import fitz  # PyMuPDF
from app.rag.embed import embed_text
from app.rag.schema import SourceDocument, GuidelineChunk
from app.rag.store import save_source_document, save_chunks
from app.rag.verify import verify_source_document, verify_chunk, VerificationError
from app.rag.versioning import log_ingestion_run
from utils.logger import get_logger

logger = get_logger(__name__)


def _split_into_sections(text: str, target_chunk_size: int = 1500) -> list[tuple[str, Optional[str]]]:
    """
    Split document text into section-heading aware passages (~300-500 tokens).
    Preserves tables and scoring criteria lists intact where possible.
    """
    paragraphs = text.split("\n\n")
    chunks: list[tuple[str, Optional[str]]] = []
    
    current_heading: Optional[str] = None
    current_buffer: list[str] = []
    current_length = 0

    for para in paragraphs:
        cleaned = para.strip()
        if not cleaned:
            continue

        # Check if line is a section heading (e.g., "1. Introduction", "SECTION A:", "## Pneumonia Management")
        if len(cleaned) < 100 and re.match(r"^(?:[A-Z0-9.\-\s]{2,15}:|\d+[\.\)]\s+[A-Z]|#{1,4}\s+[A-Z]|[A-Z\s]{4,40}$)", cleaned):
            current_heading = cleaned.strip("#").strip()
            
        current_buffer.append(cleaned)
        current_length += len(cleaned)

        if current_length >= target_chunk_size:
            chunk_text = "\n\n".join(current_buffer)
            chunks.append((chunk_text, current_heading))
            current_buffer = []
            current_length = 0

    if current_buffer:
        chunk_text = "\n\n".join(current_buffer)
        chunks.append((chunk_text, current_heading))

    return chunks


def ingest_pdf(pdf_path: str, source_meta: SourceDocument) -> int:
    """
    Ingest a PDF clinical guideline document into the Knowledge Base with complete provenance enforcement.
    """
    logger.info(f"Initiating PDF ingestion for '{pdf_path}' (doc_id={source_meta.document_id})")

    # 1. Verification Gate
    verify_source_document(source_meta)
    save_source_document(source_meta)

    # 2. Parse PDF pages
    doc = fitz.open(pdf_path)
    valid_chunks_count = 0

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        if not text or not text.strip():
            continue

        sections = _split_into_sections(text)
        for idx, (section_text, heading) in enumerate(sections):
            chunk_id = f"{source_meta.document_id}_p{page_num + 1}_c{idx + 1}"
            chunk = GuidelineChunk(
                chunk_id=chunk_id,
                source_document_id=source_meta.document_id,
                section_heading=heading,
                text=section_text,
                page_number=page_num + 1,
            )

            # Verification check
            if verify_chunk(chunk):
                embedding = embed_text(chunk.text)
                save_chunks(chunk, embedding)
                valid_chunks_count += 1

    doc.close()
    log_ingestion_run(
        source_org=source_meta.source_org,
        document_id=source_meta.document_id,
        chunk_count=valid_chunks_count,
        status="SUCCESS",
        notes=f"Ingested from PDF: {pdf_path}",
    )
    logger.info(f"Completed PDF ingestion for '{source_meta.document_id}': {valid_chunks_count} chunks indexed.")
    return valid_chunks_count


def ingest_text_file(txt_path: str, source_meta: SourceDocument) -> int:
    """
    Ingest a plain-text clinical guideline document into the Knowledge Base with complete provenance enforcement.
    """
    logger.info(f"Initiating text file ingestion for '{txt_path}' (doc_id={source_meta.document_id})")

    # 1. Verification Gate
    verify_source_document(source_meta)
    save_source_document(source_meta)

    path = Path(txt_path)
    text = path.read_text(encoding="utf-8", errors="replace")

    sections = _split_into_sections(text)
    valid_chunks_count = 0

    for idx, (section_text, heading) in enumerate(sections):
        chunk_id = f"{source_meta.document_id}_c{idx + 1}"
        chunk = GuidelineChunk(
            chunk_id=chunk_id,
            source_document_id=source_meta.document_id,
            section_heading=heading,
            text=section_text,
            page_number=1,
        )

        if verify_chunk(chunk):
            embedding = embed_text(chunk.text)
            save_chunks(chunk, embedding)
            valid_chunks_count += 1

    log_ingestion_run(
        source_org=source_meta.source_org,
        document_id=source_meta.document_id,
        chunk_count=valid_chunks_count,
        status="SUCCESS",
        notes=f"Ingested from TXT: {txt_path}",
    )
    logger.info(f"Completed text file ingestion for '{source_meta.document_id}': {valid_chunks_count} chunks indexed.")
    return valid_chunks_count


def ingest_guideline_chunk(chunk_id: str, text: str, metadata: Optional[dict] = None) -> None:
    """Backwards-compatibility wrapper for legacy chunk ingestion calls."""
    if metadata is None:
        metadata = {}

    doc_id = metadata.get("source_document_id") or metadata.get("guideline_name") or f"doc_{chunk_id[:8]}"
    source_meta = SourceDocument(
        source_org=metadata.get("source", "WHO"),
        title=metadata.get("title", f"Guideline Chunk {chunk_id}"),
        publication_date=date.today(),
        version_or_edition=metadata.get("version", "1.0"),
        url=metadata.get("url", "https://iris.who.int/guidelines"),
        license=metadata.get("license", "CC BY-NC-SA 3.0 IGO"),
        retrieved_at=date.today(),
        document_id=doc_id,
    )

    save_source_document(source_meta)
    chunk = GuidelineChunk(
        chunk_id=chunk_id,
        source_document_id=doc_id,
        section_heading=metadata.get("section_heading"),
        text=text,
    )
    if verify_chunk(chunk):
        embedding = embed_text(text)
        save_chunks(chunk, embedding)
