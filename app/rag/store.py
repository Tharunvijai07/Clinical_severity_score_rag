# app/rag/store.py
import json
import sqlite3
from datetime import date
from typing import Optional
from app.rag.schema import SourceDocument, GuidelineChunk
from rag.vector_store import VectorStore
from utils.config import _PROJECT_ROOT
from utils.logger import get_logger

logger = get_logger(__name__)

_DB_PATH = _PROJECT_ROOT / "rag_source_documents.db"


def _init_source_db() -> None:
    """Initialize SQLite database for tracking SourceDocument provenance."""
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS source_documents (
            document_id TEXT PRIMARY KEY,
            source_org TEXT NOT NULL,
            title TEXT NOT NULL,
            publication_date TEXT NOT NULL,
            version_or_edition TEXT,
            url TEXT NOT NULL,
            license TEXT NOT NULL,
            retrieved_at TEXT NOT NULL,
            metadata_json TEXT
        )
    """)
    conn.commit()
    conn.close()


_init_source_db()
_vector_store_instance: VectorStore | None = None


def _get_vector_store() -> VectorStore:
    global _vector_store_instance
    if _vector_store_instance is None:
        _vector_store_instance = VectorStore()
        _vector_store_instance.initialize()
    return _vector_store_instance


def save_source_document(meta: SourceDocument) -> None:
    """
    Persist SourceDocument metadata into SQLite provenance store.
    """
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT OR REPLACE INTO source_documents (
            document_id, source_org, title, publication_date,
            version_or_edition, url, license, retrieved_at, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            meta.document_id,
            meta.source_org,
            meta.title,
            meta.publication_date.isoformat(),
            meta.version_or_edition,
            meta.url,
            meta.license,
            meta.retrieved_at.isoformat(),
            meta.model_dump_json(),
        ),
    )
    conn.commit()
    conn.close()
    logger.info(f"Saved SourceDocument provenance: ID={meta.document_id} org={meta.source_org} title='{meta.title}'")


def get_source_document(document_id: str) -> Optional[SourceDocument]:
    """
    Retrieve SourceDocument metadata by ID.
    """
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute("SELECT metadata_json FROM source_documents WHERE document_id = ?", (document_id,))
    row = cursor.fetchone()
    conn.close()
    if row and row[0]:
        return SourceDocument(**json.loads(row[0]))
    return None


def list_source_documents() -> list[SourceDocument]:
    """
    List all stored SourceDocument objects.
    """
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute("SELECT metadata_json FROM source_documents ORDER BY publication_date DESC")
    rows = cursor.fetchall()
    conn.close()
    return [SourceDocument(**json.loads(r[0])) for r in rows if r[0]]


def save_chunks(chunk: GuidelineChunk, embedding: Optional[list[float]] = None) -> None:
    """
    Save GuidelineChunk into ChromaDB vector store with complete provenance metadata attributes.
    """
    store = _get_vector_store()
    source_meta = get_source_document(chunk.source_document_id)

    metadata = {
        "chunk_id": chunk.chunk_id,
        "source_document_id": chunk.source_document_id,
        "section_heading": chunk.section_heading or "",
        "page_number": chunk.page_number if chunk.page_number is not None else -1,
        "superseded_by": chunk.superseded_by or "",
        "source": source_meta.source_org if source_meta else "unknown",
        "title": source_meta.title if source_meta else "unknown",
        "publication_date": source_meta.publication_date.isoformat() if source_meta else "",
        "url": source_meta.url if source_meta else "",
        "license": source_meta.license if source_meta else "",
    }

    store.add_documents(
        chunks=[chunk.text],
        metadatas=[metadata],
        ids=[chunk.chunk_id],
    )
    logger.info(f"Saved GuidelineChunk: ID={chunk.chunk_id} doc={chunk.source_document_id}")
