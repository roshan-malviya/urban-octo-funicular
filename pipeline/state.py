"""
LangGraph state definition for the pipeline.

Defines the TypedDict that flows through all graph nodes,
carrying data from ingestion through extraction, validation,
and analysis.
"""

from typing import Any, Dict, List, Optional, TypedDict

from models.schemas import (
    AnalyticalSummary,
    ExtractedRecord,
    ValidatedRecord,
)


class PipelineState(TypedDict, total=False):
    """
    State object passed between LangGraph nodes.

    Each node reads from and writes to this shared state.
    """
    # --- Inputs ---
    document_path: str
    query: str

    # --- Document Preparation (Ingestion Node) ---
    raw_text: str
    raw_tables: List[Dict[str, Any]]           # pdfplumber table dicts
    document_sections: List[Dict[str, Any]]     # Section headings found
    document_chunks: List[Dict[str, Any]]       # Chunks for vector store
    chunks_indexed: int                         # Number of chunks in ChromaDB

    # --- Agent 1 Output (Extraction Node) ---
    extracted_records: List[ExtractedRecord]

    # --- Agent 2 Output (Validation Node) ---
    validated_records: List[ValidatedRecord]

    # --- Agent 3 Output (Analysis Node) ---
    analytical_summary: Optional[AnalyticalSummary]

    # --- Metadata ---
    product_name: Optional[str]
    batch_number: Optional[str]
    errors: List[str]
