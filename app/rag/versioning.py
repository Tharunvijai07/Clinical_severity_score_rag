# app/rag/versioning.py
import sqlite3
from datetime import datetime, timezone
from typing import Any
from app.rag.store import _DB_PATH, get_source_document
from utils.logger import get_logger

logger = get_logger(__name__)


def _init_versioning_db() -> None:
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ingestion_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ingested_at TEXT NOT NULL,
            source_org TEXT NOT NULL,
            document_id TEXT NOT NULL,
            chunk_count INTEGER NOT NULL,
            status TEXT NOT NULL,
            notes TEXT
        )
    """)
    conn.commit()
    conn.close()


_init_versioning_db()


def mark_superseded(old_document_id: str, new_document_id: str) -> None:
    """
    Mark an old guideline version as superseded by a newer document ID.
    This preserves old chunks for audit retrievability while flagging them as superseded.
    """
    old_doc = get_source_document(old_document_id)
    new_doc = get_source_document(new_document_id)
    
    if not old_doc:
        logger.warning(f"Cannot mark superseded: old document ID '{old_document_id}' not found.")
        return

    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE source_documents SET version_or_edition = ? WHERE document_id = ?",
        (f"Superseded by {new_document_id}", old_document_id),
    )
    conn.commit()
    conn.close()

    logger.info(f"Marked guideline '{old_document_id}' as superseded by '{new_document_id}'")


def log_ingestion_run(
    source_org: str,
    document_id: str,
    chunk_count: int,
    status: str = "SUCCESS",
    notes: str = "",
) -> None:
    """
    Log an ingestion execution run for audit trail compliance.
    """
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO ingestion_logs (ingested_at, source_org, document_id, chunk_count, status, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            source_org,
            document_id,
            chunk_count,
            status,
            notes,
        ),
    )
    conn.commit()
    conn.close()
    logger.info(f"Logged ingestion run: doc={document_id} chunks={chunk_count} status={status}")
