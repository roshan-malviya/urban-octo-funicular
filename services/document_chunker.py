"""
Section-aware document chunker.

Splits the full document text into chunks that respect section boundaries,
preserving section headings as metadata for each chunk.
"""

import re
import logging
from typing import Dict, List, Tuple

import config

logger = logging.getLogger(__name__)

# Map section number prefixes to compliance categories
SECTION_CATEGORY_MAP = {
    "3": "Master Batch Formula",
    "4": "In-Process Controls",
    "5": "In-Process Controls",
    "6": "Product Release Testing",
    "7": "Product Release Testing",
    "8": "Stability Studies",
    "9": "Stability Studies",
    "10": "Stability Studies",
}

SECTION_HEADING_RE = re.compile(r"^(\d+\.(?:\d+)?)\s+(.+)$", re.MULTILINE)


def classify_section(section_number: str) -> str:
    """
    Map a section number to a compliance category.

    Args:
        section_number: e.g., "3.2", "6.0", "8.1"

    Returns:
        Category like "Product Release Testing" or "Unknown".
    """
    major = section_number.split(".")[0]
    return SECTION_CATEGORY_MAP.get(major, "Other")


def chunk_document(
    full_text: str,
    chunk_size: int = config.CHUNK_SIZE,
    chunk_overlap: int = config.CHUNK_OVERLAP,
) -> List[Dict]:
    """
    Split document text into overlapping chunks, respecting section boundaries.

    Each chunk carries metadata about the section it belongs to.

    Returns:
        List of dicts with keys:
          - text: chunk text
          - section_heading: full heading (e.g., "6.0 Product Release Testing")
          - section_category: mapped category
          - chunk_index: sequential index
    """
    # Find all section boundaries
    section_starts = []
    for match in SECTION_HEADING_RE.finditer(full_text):
        section_starts.append({
            "pos": match.start(),
            "number": match.group(1),
            "heading": f"{match.group(1)} {match.group(2).strip()}",
            "category": classify_section(match.group(1)),
        })

    if not section_starts:
        # No sections found — chunk the whole document uniformly
        return _chunk_text_uniform(full_text, chunk_size, chunk_overlap)

    # Split text into section-based segments, then chunk each
    chunks = []
    for i, sec in enumerate(section_starts):
        start = sec["pos"]
        end = section_starts[i + 1]["pos"] if i + 1 < len(section_starts) else len(full_text)
        section_text = full_text[start:end]

        section_chunks = _chunk_text_uniform(
            section_text, chunk_size, chunk_overlap
        )
        for sc in section_chunks:
            sc["section_heading"] = sec["heading"]
            sc["section_category"] = sec["category"]
            chunks.append(sc)

    # Re-index
    for idx, chunk in enumerate(chunks):
        chunk["chunk_index"] = idx

    logger.info(f"Document chunked into {len(chunks)} chunks across {len(section_starts)} sections")
    return chunks


def _chunk_text_uniform(
    text: str, chunk_size: int, overlap: int
) -> List[Dict]:
    """Split text into fixed-size overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk_text = text[start:end]
        chunks.append({
            "text": chunk_text.strip(),
            "section_heading": "Unknown",
            "section_category": "Other",
            "chunk_index": len(chunks),
        })
        start = end - overlap
        if start >= len(text):
            break
    return chunks
