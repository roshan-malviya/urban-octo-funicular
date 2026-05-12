# 🔬 Pharma Compliance Data Extraction & Validation Pipeline

An end-to-end **agentic AI pipeline** for automated extraction, validation, and analysis of pharmaceutical Quality Control (QC) data from Product Quality Review (PQR) reports.

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                    LangGraph Pipeline                            │
│                                                                  │
│  ┌─────────┐    ┌──────────────┐    ┌──────────────┐    ┌─────┐ │
│  │ Ingest  │───▶│  Agent 1:    │───▶│  Agent 2:    │───▶│ A3: │ │
│  │ PDF +   │    │  Extraction  │    │  Validation  │    │Anal.│ │
│  │ Index   │    │  (Gemini)    │    │  (Rules+RAG) │    │     │ │
│  └─────────┘    └──────────────┘    └──────────────┘    └─────┘ │
│       │                                    ▲                     │
│       ▼                                    │                     │
│  ┌─────────┐                          ┌────────┐                │
│  │ChromaDB │◀─────── RAG Query ──────▶│ Rules  │                │
│  │(Vectors)│                          │  KB    │                │
│  └─────────┘                          └────────┘                │
└──────────────────────────────────────────────────────────────────┘
```

### Agent Roles

| Agent | Role | How It Works |
|-------|------|--------------|
| **Agent 1 — Extraction** | Table & Data Miner | Uses `pdfplumber` for table detection + Google Gemini for structured extraction. Outputs typed `ExtractedRecord` objects. |
| **Agent 2 — Validation** | Compliance Validator | **Dual validation**: (1) Deterministic rules engine against typed `ComplianceRule` objects, (2) RAG re-verification via ChromaDB against the raw document. |
| **Agent 3 — Analytics** | Data Analyst | Computes mean/median/std/Cpk via `scipy`, generates `matplotlib` charts, and uses Gemini for pharmacological insights. |

### Compliance Rules Structure

Rules are defined as **typed Pydantic models** in `knowledge/compliance_rules.py`:

```python
ComplianceRule(
    parameter="Assay",
    min_value=98.0, max_value=102.0, unit="%",
    rule_type="numeric_range",
    description="Assay result must be between 98.0%-102.0% of label claim",
)
```

Rules are organized by document section:
- **Master Batch Formula** — overages, ingredient grades
- **In-Process Controls** — hardness, friability, weight variation, disintegration
- **Product Release Testing** — assay, dissolution, uniformity, water content, impurities
- **Stability Studies** — assay, dissolution, impurities (relaxed ranges for aging)

Each rule has a `check()` method for deterministic validation and a `range_str()` method for human-readable output.

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Orchestration | LangGraph (stateful DAG) |
| LLM | Google Gemini 2.0 Flash |
| PDF Parsing | pdfplumber |
| Vector Store | ChromaDB (persistent, local) |
| Embeddings | Google text-embedding-004 |
| Data Models | Pydantic v2 |
| Analytics | scipy + numpy |
| Visualization | matplotlib |
| CLI Output | rich |

## Setup

### 1. Clone & Install

```bash
git clone <repo-url>
cd pharma-docu-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
cp .env.example .env
# Edit .env and add your Google Gemini API key:
# GOOGLE_API_KEY=your-key-here
```

Get a free API key at: https://aistudio.google.com/apikey

### 3. Generate Sample Report

```bash
python scripts/generate_sample_pdf.py
```

This creates `data/sample_qc_report.pdf` — a realistic PQR report with test data.

### 4. Run the Pipeline

```bash
# Run with default sample report
python main.py

# Run with a specific document
python main.py --document path/to/your/report.pdf

# Custom query
python main.py --query "Extract only stability data"
```

### 5. Run via API

A FastAPI server is provided to run the pipeline as a REST service.

```bash
python api.py
```

Test the API using curl:
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/analyze-report" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@data/sample_qc_report.pdf"
```

### 6. Run via Docker

The pipeline and API are fully containerized. You can run it seamlessly using Docker Compose:

```bash
# Pass the API key to the container when launching
GOOGLE_API_KEY="your-key-here" docker-compose up -d --build
```
*(If your API key is already in the `.env` file, simply running `docker-compose up -d --build` is sufficient)*.

The API will be available at `http://localhost:8000`. You can also access the interactive Swagger UI at `http://localhost:8000/docs` to test PDF uploads directly from your browser.

## Output

The pipeline generates three output files in `output/`:

### 1. `validation_report.json` — Primary Deliverable

```json
[
  {
    "section_heading": "6.0 Product Release Testing",
    "section_category": "Product Release Testing",
    "table_name": "Finished Product Analysis",
    "parameter": "Assay – Amlodipine",
    "extracted_value": 99.8,
    "unit": "%",
    "compliance_range": "98.0–102.0 %",
    "validation_status": "PASS",
    "validation_notes": "99.8 is within [98.0, 102.0] % | RAG: Value confirmed",
    "rag_verified": true
  }
]
```

### 2. `analytical_summary.json` — Statistical Insights

```json
{
  "total_parameters_checked": 25,
  "pass_count": 22,
  "fail_count": 0,
  "not_applicable_count": 3,
  "pass_rate": 100.0,
  "parameter_statistics": [...],
  "insights": [
    "All parameters within specification — batch quality is excellent",
    "Assay Cpk of 2.15 indicates a highly capable process"
  ]
}
```

### 3. `charts/` — Visualizations

- `compliance_summary.png` — Pass/Fail bar chart
- `assay_histogram.png` — Distribution with spec limits
- `cpk_summary.png` — Process capability index

## Project Structure

```
pharma-docu-agent/
├── main.py                         # Entry point
├── config.py                       # Configuration management
├── requirements.txt
├── .env.example
├── pipeline/
│   ├── state.py                    # LangGraph state TypedDict
│   └── graph.py                    # Graph construction (nodes + edges)
├── agents/
│   ├── extraction_agent.py         # Agent 1: LLM-powered table extraction
│   ├── validation_agent.py         # Agent 2: Rules + RAG validation
│   └── analytical_agent.py         # Agent 3: Stats + charts + insights
├── knowledge/
│   ├── compliance_rules.py         # Typed compliance rules KB
│   └── prompts.py                  # Dynamic system prompts per agent
├── services/
│   ├── pdf_processor.py            # PDF ingestion with pdfplumber
│   ├── value_normalizer.py         # Q.S., *, @, Nil handling
│   ├── document_chunker.py         # Section-aware text splitting
│   ├── vector_store.py             # ChromaDB wrapper
│   └── chart_generator.py          # matplotlib visualizations
├── models/
│   └── schemas.py                  # All Pydantic data models
├── scripts/
│   └── generate_sample_pdf.py      # Sample PQR report generator
├── data/
│   └── sample_qc_report.pdf        # Generated sample report
└── output/
    ├── validation_report.json
    ├── analytical_summary.json
    ├── pipeline_output.json
    └── charts/
```

## Design Decisions

1. **LangGraph over CrewAI**: Chosen for explicit state management, debuggability, and deterministic execution flow. Each node has clear input/output contracts via the `PipelineState` TypedDict.

2. **Dual Validation in Agent 2**: The validation agent performs both (a) deterministic rule checking via Python code and (b) RAG re-verification against the raw document. This catches both compliance violations AND extraction errors.

3. **pdfplumber over Camelot**: Primary PDF parser due to better handling of lattice-based tables (bordered tables like those in the PQR report). The LLM serves as a secondary extraction layer for edge cases.

4. **Value Normalizer as a separate service**: Footnote markers (`*`, `@`), non-numeric values (`Q.S.`, `Nil`), and categorical values (`Complies`) are handled before they reach the validation agent, ensuring clean data flow.

5. **Google Gemini**: Selected for cost-effectiveness and strong structured output support. The pipeline uses `response_mime_type="application/json"` for reliable JSON extraction.
