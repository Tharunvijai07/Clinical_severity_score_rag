"""
rag/pdf_parser.py
─────────────────
Extracts text from PDF files using PyMuPDF (fitz) with OCR fallback for scanned image PDFs.
Includes PII header stripping for patient privacy.
"""
from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Union

import pymupdf as fitz  # PyMuPDF

from utils.logger import get_logger

logger = get_logger(__name__)

_PII_HEADER_RE = re.compile(
    r"(?i)^(?:patient\s*name|mrn|medical\s*record(?:\s*number)?|dob|date\s*of\s*birth|birth\s*date|social\s*security|ssn|phone|mobile|telephone|address|email|physician|attending\s*physician|doctor|room/bed|ward/unit)\s*[:=-]\s*.*$"
)


def sanitize_clinical_report_text(text: str) -> str:
    """Preserve all clinical text, notes, findings, and lab values while removing explicit PII headers."""
    if not text or not text.strip():
        return ""

    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue

        # Skip explicit PII/PHI header metadata lines
        if _PII_HEADER_RE.match(line):
            continue

        cleaned_lines.append(line)

    result = "\n".join(cleaned_lines)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def _ocr_page(page: fitz.Page) -> str:
    """Fallback OCR for scanned PDF pages without embedded text layer."""
    try:
        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(dpi=150)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        ocr_text = pytesseract.image_to_string(img)
        return ocr_text.strip()
    except Exception as exc:
        logger.debug(f"OCR fallback skipped or unavailable: {exc}")
        return ""


def extract_text_from_pdf(source: Union[str, Path, bytes, io.BytesIO]) -> str:
    """
    Extract and return all text from a PDF, using OCR fallback for scanned pages.
    """
    try:
        if isinstance(source, (str, Path)):
            doc = fitz.open(str(source))
            logger.info(f"Opened PDF from path: {source}  ({doc.page_count} pages)")
        elif isinstance(source, bytes):
            doc = fitz.open(stream=source, filetype="pdf")
            logger.info(f"Opened PDF from bytes ({doc.page_count} pages)")
        elif isinstance(source, io.BytesIO):
            doc = fitz.open(stream=source.read(), filetype="pdf")
            logger.info(f"Opened PDF from BytesIO ({doc.page_count} pages)")
        else:
            raise TypeError(f"Unsupported source type: {type(source)}")

        pages: list[str] = []
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            
            # OCR fallback for scanned pages with no embedded text
            if not text:
                logger.info(f"Page {page_num} has no text layer — attempting OCR fallback...")
                text = _ocr_page(page)

            if text:
                pages.append(f"[Page {page_num}]\n{text}")

        doc.close()

        full_text = "\n\n".join(pages)
        sanitized = sanitize_clinical_report_text(full_text)
        logger.info(
            f"Extracted {len(full_text):,} chars across {len(pages)} pages; "
            f"kept {len(sanitized):,} chars after filtering personal metadata."
        )
        return sanitized

    except Exception as exc:
        logger.error(f"PDF extraction failed: {exc}")
        raise


def extract_text_from_txt(source: Union[str, Path]) -> str:
    """Fallback: read plain-text knowledge-base files (.txt)."""
    path = Path(source)
    text = path.read_text(encoding="utf-8", errors="replace")
    logger.info(f"Read text file: {path.name}  ({len(text):,} characters)")
    return text
