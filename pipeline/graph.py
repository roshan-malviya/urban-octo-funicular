"""
LangGraph pipeline definition.

Constructs a directed graph with four nodes:
  1. ingest  — PDF parsing + chunking + vector store indexing
  2. extract — Agent 1 extracts structured data from tables
  3. validate — Agent 2 validates against rules + RAG
  4. analyze — Agent 3 computes statistics + generates charts

Edges:
  ingest → extract → validate → analyze → END
  (with error handling at each stage)
"""

import logging
import re
from typing import Any, Dict

from langgraph.graph import END, StateGraph

from agents.extraction_agent import ExtractionAgent
from agents.validation_agent import ValidationAgent
from agents.analytical_agent import AnalyticalAgent
from pipeline.state import PipelineState
from services.document_chunker import chunk_document
from services.pdf_processor import load_pdf
from services.vector_store import VectorStore

logger = logging.getLogger(__name__)

# Shared instances (initialized once, reused across nodes)
_vector_store = VectorStore()
_extraction_agent = None
_validation_agent = None
_analytical_agent = None


def _get_extraction_agent() -> ExtractionAgent:
    global _extraction_agent
    if _extraction_agent is None:
        _extraction_agent = ExtractionAgent()
    return _extraction_agent


def _get_validation_agent() -> ValidationAgent:
    global _validation_agent
    if _validation_agent is None:
        _validation_agent = ValidationAgent(_vector_store)
    return _validation_agent


def _get_analytical_agent() -> AnalyticalAgent:
    global _analytical_agent
    if _analytical_agent is None:
        _analytical_agent = AnalyticalAgent()
    return _analytical_agent


# =====================================================================
# Node Functions
# =====================================================================

def ingest_document(state: PipelineState) -> Dict[str, Any]:
    """
    Node 1: Document ingestion.

    - Load PDF with pdfplumber
    - Extract text and tables
    - Chunk document (section-aware)
    - Index chunks into ChromaDB
    """
    logger.info("=" * 60)
    logger.info("NODE: Document Ingestion")
    logger.info("=" * 60)

    errors = list(state.get("errors", []))

    # --- Step 1: Load PDF (critical — fails the node if it fails) ---
    try:
        doc = load_pdf(state["document_path"])
    except Exception as e:
        logger.error(f"PDF loading failed: {e}")
        errors.append(f"PDF loading error: {str(e)}")
        return {
            "raw_text": "",
            "raw_tables": [],
            "document_sections": [],
            "document_chunks": [],
            "chunks_indexed": 0,
            "errors": errors,
        }

    # --- Step 2: Chunk the document ---
    chunks = chunk_document(doc.full_text)

    # --- Step 3: Index into vector store (non-critical — RAG is optional) ---
    num_indexed = 0
    try:
        num_indexed = _vector_store.index_chunks(chunks)
    except Exception as e:
        logger.warning(f"Vector store indexing failed (RAG will be unavailable): {e}")
        errors.append(f"Vector store warning: {str(e)}")

    # --- Step 4: Extract metadata from text ---
    product_name = None
    batch_number = None

    name_match = re.search(
        r"product\s*name\s*:?\s*([A-Z][A-Z\s\-]+)",
        doc.full_text[:3000],
        re.IGNORECASE,
    )
    if name_match:
        product_name = name_match.group(1).strip()

    batch_match = re.search(
        r"batch\s*no\.?\s*:?\s*([A-Z0-9\-]+)",
        doc.full_text[:3000],
        re.IGNORECASE,
    )
    if batch_match:
        batch_number = batch_match.group(1).strip()

    logger.info(
        f"Ingestion complete: {len(doc.pages)} pages, "
        f"{len(doc.tables)} tables, {num_indexed} chunks indexed"
    )

    return {
        "raw_text": doc.full_text,
        "raw_tables": doc.tables,
        "document_sections": doc.sections,
        "document_chunks": chunks,
        "chunks_indexed": num_indexed,
        "product_name": product_name,
        "batch_number": batch_number,
        "errors": errors,
    }


def extract_data(state: PipelineState) -> Dict[str, Any]:
    """
    Node 2: Data extraction via Agent 1.

    Uses the Extraction Agent to identify and extract structured
    data from the PDF tables.
    """
    logger.info("=" * 60)
    logger.info("NODE: Data Extraction (Agent 1)")
    logger.info("=" * 60)

    errors = list(state.get("errors", []))

    if not state.get("raw_tables"):
        errors.append("No tables found in document — skipping extraction")
        return {"extracted_records": [], "errors": errors}

    try:
        agent = _get_extraction_agent()

        # Reconstruct PDF document from state for the agent
        from services.pdf_processor import PDFDocument
        doc = PDFDocument(path=state["document_path"])
        doc.full_text = state.get("raw_text", "")
        doc.tables = state.get("raw_tables", [])
        doc.sections = state.get("document_sections", [])

        records = agent.extract(doc, state["query"])

        logger.info(f"Extraction complete: {len(records)} records extracted")
        return {"extracted_records": records, "errors": errors}

    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        errors.append(f"Extraction error: {str(e)}")
        return {"extracted_records": [], "errors": errors}


def validate_data(state: PipelineState) -> Dict[str, Any]:
    """
    Node 3: Data validation via Agent 2.

    Validates each extracted record against compliance rules
    and cross-checks with the raw document via RAG.
    """
    logger.info("=" * 60)
    logger.info("NODE: Data Validation (Agent 2)")
    logger.info("=" * 60)

    errors = list(state.get("errors", []))
    records = state.get("extracted_records", [])

    if not records:
        errors.append("No extracted records to validate")
        return {"validated_records": [], "errors": errors}

    try:
        agent = _get_validation_agent()
        validated = agent.validate(records)

        logger.info(f"Validation complete: {len(validated)} records validated")
        return {"validated_records": validated, "errors": errors}

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        errors.append(f"Validation error: {str(e)}")
        return {"validated_records": [], "errors": errors}


def analyze_data(state: PipelineState) -> Dict[str, Any]:
    """
    Node 4: Analytical summary via Agent 3.

    Computes statistics, generates charts, and provides
    pharmacological insights.
    """
    logger.info("=" * 60)
    logger.info("NODE: Data Analysis (Agent 3)")
    logger.info("=" * 60)

    errors = list(state.get("errors", []))
    records = state.get("validated_records", [])

    if not records:
        errors.append("No validated records to analyze")
        return {"analytical_summary": None, "errors": errors}

    try:
        agent = _get_analytical_agent()
        summary = agent.analyze(records)

        logger.info(
            f"Analysis complete: {summary.total_parameters_checked} params, "
            f"{len(summary.chart_paths)} charts, {len(summary.insights)} insights"
        )
        return {"analytical_summary": summary, "errors": errors}

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        errors.append(f"Analysis error: {str(e)}")
        return {"analytical_summary": None, "errors": errors}


# =====================================================================
# Graph Construction
# =====================================================================

def build_pipeline() -> StateGraph:
    """
    Construct and compile the LangGraph pipeline.

    Graph:
      ingest → extract → validate → analyze → END
    """
    graph = StateGraph(PipelineState)

    # Add nodes
    graph.add_node("ingest", ingest_document)
    graph.add_node("extract", extract_data)
    graph.add_node("validate", validate_data)
    graph.add_node("analyze", analyze_data)

    # Add edges (linear flow)
    graph.add_edge("ingest", "extract")
    graph.add_edge("extract", "validate")
    graph.add_edge("validate", "analyze")
    graph.add_edge("analyze", END)

    # Set entry point
    graph.set_entry_point("ingest")

    logger.info("Pipeline graph built: ingest → extract → validate → analyze → END")
    return graph.compile()
