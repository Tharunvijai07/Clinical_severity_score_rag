# app/rag/schema.py
from datetime import date
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl


class SourceDocument(BaseModel):
    source_org: str = Field(..., description="Authoritative source organization, e.g. 'WHO', 'NICE', 'CDC', 'IDSA', 'AASLD'")
    title: str = Field(..., description="Full title of the clinical guideline document")
    publication_date: date = Field(..., description="Date document was officially published")
    version_or_edition: Optional[str] = Field(default=None, description="Version, edition, or update release tag")
    url: str = Field(..., description="Resolvable URL to publishing organization source page")
    license: str = Field(..., description="License governing reuse, e.g. 'CC BY-NC-SA 3.0 IGO', 'Public Domain (US Gov)'")
    retrieved_at: date = Field(..., description="Date document was retrieved/ingested")
    document_id: str = Field(..., description="Stable unique ID from source (DOI, PMID, IRIS handle, NICE ID)")


class GuidelineChunk(BaseModel):
    chunk_id: str = Field(..., description="Unique chunk identifier")
    source_document_id: str = Field(..., description="Foreign key reference to SourceDocument.document_id")
    section_heading: Optional[str] = Field(default=None, description="Section or chapter heading for context retention")
    text: str = Field(..., description="Cleaned guideline chunk text content")
    page_number: Optional[int] = Field(default=None, description="Page number in original document if applicable")
    superseded_by: Optional[str] = Field(default=None, description="Document ID of newer guideline version if superseded")
