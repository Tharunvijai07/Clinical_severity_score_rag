# app/audit/audit_logger.py
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from utils.config import _PROJECT_ROOT
from utils.logger import get_logger

logger = get_logger(__name__)

_DB_PATH = _PROJECT_ROOT / "assessments_audit.db"


def _init_db() -> None:
    """Initialize SQLite table for storing audit trail snapshots."""
    conn = sqlite3.connect(str(_DB_PATH))
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            extracted_record_snapshot TEXT NOT NULL,
            rule_versions TEXT NOT NULL,
            rule_results TEXT NOT NULL,
            retrieved_chunk_ids TEXT NOT NULL,
            raw_llm_output TEXT,
            validated_output TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# Initialize table on module import
_init_db()


def log_assessment_audit(
    assessment_id: str,
    extracted_record: dict[str, Any],
    rule_results: list[dict[str, Any]],
    rule_versions: dict[str, str],
    retrieved_chunk_ids: list[str],
    raw_llm_output: str,
    validated_output: dict[str, Any],
) -> None:
    """
    Persist audit trail snapshot for a clinical assessment execution.
    """
    try:
        conn = sqlite3.connect(str(_DB_PATH))
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO audit_assessments (
                assessment_id, created_at, extracted_record_snapshot,
                rule_versions, rule_results, retrieved_chunk_ids,
                raw_llm_output, validated_output
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                datetime.now(timezone.utc).isoformat(),
                json.dumps(extracted_record),
                json.dumps(rule_versions),
                json.dumps(rule_results),
                json.dumps(retrieved_chunk_ids),
                raw_llm_output,
                json.dumps(validated_output),
            ),
        )
        conn.commit()
        conn.close()
        logger.info(f"Audit log saved for assessment ID: {assessment_id}")
    except Exception as exc:
        logger.error(f"Failed to write audit log: {exc}")
