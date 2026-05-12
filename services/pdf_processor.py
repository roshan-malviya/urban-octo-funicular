"""
PDF Processor — loads PDFs with pdfplumber, extracts text and tables.

Handles:
  - Page-by-page text extraction
  - Lattice-based table detection
  - Header/footer stripping
  - Multi-line cell joining
"""

import re
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pdfplumber

logger = logging.getLogger(__name__)

# Regex to detect page headers/footers to strip
HEADER_FOOTER_PATTERNS = [
    re.compile(r"Page\s+\d+\s+of\s+\d+", re.IGNORECASE),
    re.compile(r"PQR\s*(?:No\.?\s*:?\s*)?[A-Z0-9:\-]+", re.IGNORECASE),
    re.compile(r"PRODUCT\s+QUALITY\s+REVIEW", re.IGNORECASE),
    re.compile(r"^AI\s+labs\s+\d+", re.IGNORECASE),
]

# Regex to detect section headings like "3.0 Review of Master Batch Formula"
SECTION_HEADING_PATTERN = re.compile(
    r"^(\d+\.(?:\d+)?)\s+(.+)$", re.MULTILINE
)


class PDFDocument:
    """Parsed representation of a PDF document."""

    def __init__(self, path: str):
        self.path = path
        self.pages: List[Dict[str, Any]] = []
        self.full_text: str = ""
        self.tables: List[Dict[str, Any]] = []
        self.sections: List[Dict[str, Any]] = []

    def summary(self) -> str:
        return (
            f"PDF: {self.path}\n"
            f"  Pages: {len(self.pages)}\n"
            f"  Tables found: {len(self.tables)}\n"
            f"  Sections found: {len(self.sections)}\n"
            f"  Total text chars: {len(self.full_text)}"
        )


def _strip_headers_footers(text: str) -> str:
    """Remove known header/footer patterns from page text."""
    for pattern in HEADER_FOOTER_PATTERNS:
        text = pattern.sub("", text)
    return text.strip()


def _join_multiline_cells(table: List[List[Optional[str]]]) -> List[List[str]]:
    """
    Clean extracted table cells:
    - Replace None with empty string
    - Strip whitespace
    - Join multi-line content within cells
    """
    cleaned = []
    for row in table:
        cleaned_row = []
        for cell in row:
            if cell is None:
                cleaned_row.append("")
            else:
                # Join multiple lines within a cell into a single line
                joined = " ".join(cell.split())
                cleaned_row.append(joined.strip())
        cleaned.append(cleaned_row)
    return cleaned


def _extract_sections(full_text: str) -> List[Dict[str, Any]]:
    """
    Parse section headings from the full document text.

    Returns a list of dicts with:
      - section_number: "3.0", "3.1", etc.
      - heading: "Review of Master Batch Formula"
      - start_pos: character position in full_text
    """
    sections = []
    for match in SECTION_HEADING_PATTERN.finditer(full_text):
        sections.append({
            "section_number": match.group(1),
            "heading": match.group(2).strip(),
            "start_pos": match.start(),
            "full_heading": f"{match.group(1)} {match.group(2).strip()}",
        })
    return sections


def _find_table_section(
    page_num: int,
    table_top: float,
    page_text: str,
    sections: List[Dict[str, Any]],
) -> str:
    """
    Determine which section a table belongs to based on its position.
    Falls back to the last known section heading on the page.
    """
    # Find section headings on this page's text
    page_sections = []
    for match in SECTION_HEADING_PATTERN.finditer(page_text):
        page_sections.append({
            "heading": f"{match.group(1)} {match.group(2).strip()}",
            "pos": match.start(),
        })

    if page_sections:
        # Return the last heading that appears before the table
        return page_sections[-1]["heading"]

    return f"Page {page_num + 1} (section unknown)"


def load_pdf(file_path: str) -> PDFDocument:
    """
    Load and parse a PDF document.

    Extracts:
      1. Page-by-page text (with headers/footers stripped)
      2. All tables with their page numbers and section context
      3. Section headings

    Args:
        file_path: Path to the PDF file.

    Returns:
        PDFDocument with extracted content.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    doc = PDFDocument(path=file_path)
    all_text_parts = []

    logger.info(f"Loading PDF: {file_path}")

    with pdfplumber.open(file_path) as pdf:
        for page_idx, page in enumerate(pdf.pages):
            # --- Extract text ---
            raw_text = page.extract_text() or ""
            clean_text = _strip_headers_footers(raw_text)

            doc.pages.append({
                "page_number": page_idx + 1,
                "raw_text": raw_text,
                "clean_text": clean_text,
                "width": page.width,
                "height": page.height,
            })
            all_text_parts.append(clean_text)

            # --- Extract tables ---
            try:
                tables = page.extract_tables() or []
            except Exception as e:
                logger.warning(f"Table extraction failed on page {page_idx + 1}: {e}")
                tables = []

            for tbl_idx, raw_table in enumerate(tables):
                if not raw_table or len(raw_table) < 2:
                    continue  # Skip empty or header-only tables

                cleaned = _join_multiline_cells(raw_table)
                headers = cleaned[0] if cleaned else []
                data_rows = cleaned[1:] if len(cleaned) > 1 else []

                section = _find_table_section(
                    page_idx, 0, clean_text, doc.sections
                )

                doc.tables.append({
                    "page_number": page_idx + 1,
                    "table_index": tbl_idx,
                    "section_heading": section,
                    "headers": headers,
                    "rows": data_rows,
                    "num_rows": len(data_rows),
                    "num_cols": len(headers),
                })

    # --- Build full text and extract sections ---
    doc.full_text = "\n\n".join(all_text_parts)
    doc.sections = _extract_sections(doc.full_text)

    # Re-assign section headings to tables now that we have all sections
    for table in doc.tables:
        page_idx = table["page_number"] - 1
        if page_idx < len(doc.pages):
            table["section_heading"] = _find_table_section(
                page_idx, 0,
                doc.pages[page_idx]["clean_text"],
                doc.sections,
            )

    logger.info(doc.summary())
    return doc


def tables_to_text(doc: PDFDocument) -> str:
    """
    Convert extracted tables to a readable text format
    suitable for sending to an LLM.
    """
    parts = []
    for i, table in enumerate(doc.tables):
        parts.append(f"\n--- TABLE {i+1} (Page {table['page_number']}) ---")
        parts.append(f"Section: {table['section_heading']}")
        parts.append(f"Headers: {' | '.join(table['headers'])}")
        for row_idx, row in enumerate(table["rows"]):
            parts.append(f"  Row {row_idx}: {' | '.join(row)}")
    return "\n".join(parts)
