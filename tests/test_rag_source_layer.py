# tests/test_rag_source_layer.py
import pytest
from datetime import date
from pydantic import ValidationError
from app.rag.schema import SourceDocument, GuidelineChunk
from app.rag.verify import verify_source_document, verify_chunk, VerificationError
from app.rag.store import save_source_document, get_source_document, save_chunks
from app.rag.ingest_who import ingest_who_guideline


def test_source_document_schema_validation():
    # Complete valid SourceDocument
    valid_doc = SourceDocument(
        source_org="WHO",
        title="WHO Sepsis Management Guidelines",
        publication_date=date(2023, 5, 10),
        url="https://iris.who.int/handle/10665/345678",
        license="CC BY-NC-SA 3.0 IGO",
        retrieved_at=date.today(),
        document_id="WHO_IRIS_10665_345678",
    )
    assert valid_doc.source_org == "WHO"

    # Missing mandatory field (url) raises ValidationError
    with pytest.raises(ValidationError):
        SourceDocument(
            source_org="WHO",
            title="Invalid Doc",
            publication_date=date(2023, 1, 1),
            license="CC BY",
            retrieved_at=date.today(),
            document_id="WHO_001",
        )


def test_verification_gate_validation():
    valid_doc = SourceDocument(
        source_org="CDC",
        title="CDC Sepsis Clinical Guidance",
        publication_date=date(2024, 1, 15),
        url="https://www.cdc.gov/sepsis/clinicalcare/index.html",
        license="Public Domain (US Gov)",
        retrieved_at=date.today(),
        document_id="CDC_SEPSIS_2024",
    )
    warnings = verify_source_document(valid_doc)
    assert len(warnings) == 0

    # Invalid URL scheme fails verification gate
    invalid_url_doc = SourceDocument(
        source_org="NICE",
        title="NICE Pneumonia Guidance",
        publication_date=date(2023, 6, 1),
        url="invalid_url_string",
        license="NICE AI License",
        retrieved_at=date.today(),
        document_id="NICE_NG138",
    )
    with pytest.raises(VerificationError):
        verify_source_document(invalid_url_doc)


def test_duplicate_chunk_suppression():
    chunk1 = GuidelineChunk(
        chunk_id="chunk_test_001",
        source_document_id="WHO_001",
        text="Patients with suspected sepsis and qSOFA score >= 2 require immediate clinical evaluation.",
    )
    assert verify_chunk(chunk1) is True

    # Identical text chunk is suppressed by duplicate check
    chunk2 = GuidelineChunk(
        chunk_id="chunk_test_002",
        source_document_id="WHO_002",
        text="Patients with suspected sepsis and qSOFA score >= 2 require immediate clinical evaluation.",
    )
    assert verify_chunk(chunk2) is False


def test_source_document_sqlite_persistence():
    doc = SourceDocument(
        source_org="IDSA",
        title="IDSA Pneumonia Management Guidelines",
        publication_date=date(2023, 9, 1),
        url="https://www.idsociety.org/practice-guideline/pneumonia/",
        license="Public Clinical Practice Guideline",
        retrieved_at=date.today(),
        document_id="IDSA_PNEUMONIA_2023",
    )
    save_source_document(doc)
    retrieved = get_source_document("IDSA_PNEUMONIA_2023")
    assert retrieved is not None
    assert retrieved.title == "IDSA Pneumonia Management Guidelines"
    assert retrieved.source_org == "IDSA"
