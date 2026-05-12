"""
Configuration management for the Pharma Compliance Pipeline.
Loads settings from environment variables with sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- Project Paths ---
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_ROOT / "data"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", PROJECT_ROOT / "output"))
CHROMA_DB_DIR = Path(os.getenv("CHROMA_DB_DIR", PROJECT_ROOT / "chroma_db"))
CHARTS_DIR = OUTPUT_DIR / "charts"

# Ensure directories exist
for dir_path in [DATA_DIR, OUTPUT_DIR, CHROMA_DB_DIR, CHARTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# --- LLM Configuration ---
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")

# --- ChromaDB Configuration ---
CHROMA_COLLECTION_NAME = "pqr_document_chunks"
CHROMA_TOP_K = 5  # Number of chunks to retrieve for RAG

# --- Pipeline Settings ---
CHUNK_SIZE = 1500  # Characters per chunk
CHUNK_OVERLAP = 200  # Overlap between chunks
MAX_RETRIES = 5  # Max LLM call retries per agent
