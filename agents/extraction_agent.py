"""
Agent 1 — Extraction Agent (Table & Data Miner)

Responsibilities:
  - Receives raw tables extracted by pdfplumber + document text
  - Uses LLM to identify relevant QC tables and extract structured data
  - Normalizes values (strip footnotes, handle Q.S./Nil)
  - Outputs a list of ExtractedRecord objects
"""

import json
import logging
import time
from typing import Any, Dict, List

import google.generativeai as genai

import config
from knowledge.prompts import extraction_agent_system_prompt
from models.schemas import ExtractedRecord
from services.pdf_processor import PDFDocument, tables_to_text
from services.value_normalizer import normalize_value

logger = logging.getLogger(__name__)


class ExtractionAgent:
    """Agent 1: Extracts structured data from PDF tables using LLM."""

    def __init__(self):
        genai.configure(api_key=config.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel(
            config.GEMINI_MODEL,
            system_instruction=extraction_agent_system_prompt(),
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                temperature=0.1,  # Low temp for accuracy
            ),
        )
        logger.info("ExtractionAgent initialized")

    def extract(self, document: PDFDocument, query: str) -> List[ExtractedRecord]:
        """
        Extract structured records from the document.

        Args:
            document: Parsed PDF document.
            query: User query specifying what to extract.

        Returns:
            List of ExtractedRecord objects.
        """
        # Build context for the LLM
        tables_text = tables_to_text(document)
        sections_text = "\n".join(
            f"  - {s['full_heading']}" for s in document.sections
        )

        prompt = f"""USER QUERY: {query}

DOCUMENT SECTIONS:
{sections_text}

EXTRACTED TABLES FROM DOCUMENT:
{tables_text}

DOCUMENT TEXT (first 5000 chars for context):
{document.full_text[:5000]}

---
Based on the user query, extract ALL relevant numerical data from the tables above.
Return a JSON array of extracted records following the schema in your instructions.
Focus on tables related to Product Release Testing and Stability Studies,
but also capture In-Process Controls and Master Batch Formula data if present.
"""

        logger.info(f"Sending extraction request to LLM ({len(prompt)} chars)")

        # Retry with exponential backoff for rate limits
        raw_json = None
        max_retries = config.MAX_RETRIES + 1
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                raw_json = response.text
                break
            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower() or "rate" in str(e).lower():
                    wait = min(30 * (2 ** attempt), 120)
                    logger.warning(f"Rate limited (attempt {attempt+1}/{max_retries}), waiting {wait}s...")
                    time.sleep(wait)
                    if attempt == max_retries - 1:
                        logger.error(f"Extraction failed after {max_retries} retries: {e}")
                        return []
                else:
                    logger.error(f"Extraction failed: {e}")
                    return []

        if raw_json is None:
            logger.error("No response received from LLM")
            return []

        # Parse the JSON response
        try:
            records_data = json.loads(raw_json)
            if not isinstance(records_data, list):
                records_data = [records_data]
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.error(f"Raw response: {raw_json[:500]}")
            return []

        # Build ExtractedRecord objects
        records = []
        for item in records_data:
            raw_val = str(item.get("raw_value", ""))
            normalized = normalize_value(raw_val)

            record = ExtractedRecord(
                section_heading=item.get("section_heading", "Unknown"),
                section_category=item.get("section_category", "Other"),
                table_name=item.get("table_name", ""),
                row_index=item.get("row_index", 0),
                parameter=item.get("parameter", ""),
                raw_value=raw_val,
                cleaned_value=normalized.cleaned_value if normalized.cleaned_value is not None else item.get("cleaned_value"),
                value_type=normalized.value_type,
                unit=item.get("unit"),
                column_header=item.get("column_header", ""),
                specification=item.get("specification"),
            )
            records.append(record)

        logger.info(f"Extracted {len(records)} records from document")
        return records
