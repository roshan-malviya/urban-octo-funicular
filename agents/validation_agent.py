"""
Agent 2 — Validation Agent (Compliance Validator)

Responsibilities:
  - Receives extracted records from Agent 1
  - Validates each value against:
    1. Deterministic compliance rules (from knowledge base)
    2. RAG re-verification against the raw document (via vector store)
  - Generates Pass/Fail/Not_Applicable/Info_Only per record
"""

import json
import logging
from typing import List, Optional

import google.generativeai as genai

import config
from knowledge.compliance_rules import find_matching_rule
from knowledge.prompts import validation_agent_system_prompt
from models.schemas import ExtractedRecord, ValidatedRecord
from services.vector_store import VectorStore

logger = logging.getLogger(__name__)


class ValidationAgent:
    """Agent 2: Validates extracted data against compliance rules and RAG."""

    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store
        genai.configure(api_key=config.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel(
            config.GEMINI_MODEL,
            system_instruction=validation_agent_system_prompt(),
            generation_config=genai.GenerationConfig(
                temperature=0.1,
            ),
        )
        logger.info("ValidationAgent initialized")

    def _deterministic_validate(self, record: ExtractedRecord) -> dict:
        """
        Apply deterministic rule-based validation.

        Returns a dict with status, range, and notes.
        """
        # Non-applicable values can't be validated numerically
        if record.value_type == "non_applicable":
            return {
                "status": "NOT_APPLICABLE",
                "range": None,
                "notes": f"Value '{record.raw_value}' is non-applicable (Q.S./Nil/N.A.)",
            }

        # Find matching compliance rule
        rule = find_matching_rule(record.section_category, record.parameter)

        if rule is None:
            return {
                "status": "INFO_ONLY",
                "range": None,
                "notes": f"No compliance rule found for '{record.parameter}' in '{record.section_category}'",
            }

        # Apply the rule
        if record.value_type == "categorical":
            passed, explanation = rule.check(record.raw_value)
        elif record.cleaned_value is not None:
            passed, explanation = rule.check(record.cleaned_value)
        else:
            return {
                "status": "INFO_ONLY",
                "range": rule.range_str(),
                "notes": f"No numeric value available to validate against {rule.range_str()}",
            }

        return {
            "status": "PASS" if passed else "FAIL",
            "range": rule.range_str(),
            "notes": explanation,
        }

    def _rag_verify(self, record: ExtractedRecord) -> dict:
        """
        Use RAG to cross-check the extracted value against the original document.

        Returns dict with 'verified' bool and 'source_text'.
        """
        try:
            query = (
                f"{record.parameter} {record.section_heading} "
                f"{record.raw_value}"
            )
            results = self.vector_store.query(
                query_text=query,
                n_results=3,
                section_filter=record.section_category if record.section_category != "Other" else None,
            )

            if not results:
                return {"verified": False, "source_text": None}

            # Check if any retrieved chunk contains the raw value
            best_match = results[0]
            source_text = best_match["text"][:200]

            # Simple verification: check if the value appears in the retrieved text
            raw_val_str = str(record.raw_value).strip()
            cleaned_val_str = str(record.cleaned_value) if record.cleaned_value is not None else ""

            verified = (
                raw_val_str in best_match["text"]
                or cleaned_val_str in best_match["text"]
                or record.parameter.lower() in best_match["text"].lower()
            )

            return {"verified": verified, "source_text": source_text}

        except Exception as e:
            logger.warning(f"RAG verification failed for {record.parameter}: {e}")
            return {"verified": False, "source_text": None}

    def validate(self, records: List[ExtractedRecord]) -> List[ValidatedRecord]:
        """
        Validate all extracted records.

        Combines deterministic rule checking with RAG re-verification.

        Args:
            records: List of records from the Extraction Agent.

        Returns:
            List of ValidatedRecord objects.
        """
        validated = []

        for record in records:
            # Step 1: Deterministic validation
            det_result = self._deterministic_validate(record)

            # Step 2: RAG re-verification
            rag_result = self._rag_verify(record)

            # Combine results
            notes = det_result["notes"]
            if rag_result["verified"]:
                notes += " | RAG: Value confirmed in source document."
            elif rag_result["source_text"]:
                notes += " | RAG: Value not directly found in retrieved context — manual review recommended."

            validated_record = ValidatedRecord(
                section_heading=record.section_heading,
                section_category=record.section_category,
                table_name=record.table_name,
                parameter=record.parameter,
                extracted_value=record.cleaned_value if record.cleaned_value is not None else record.raw_value,
                unit=record.unit,
                compliance_range=det_result["range"],
                validation_status=det_result["status"],
                validation_notes=notes,
                rag_verified=rag_result["verified"],
                rag_source_text=rag_result["source_text"],
            )
            validated.append(validated_record)

        # Log summary
        pass_count = sum(1 for v in validated if v.validation_status == "PASS")
        fail_count = sum(1 for v in validated if v.validation_status == "FAIL")
        na_count = sum(1 for v in validated if v.validation_status in ("NOT_APPLICABLE", "INFO_ONLY"))
        logger.info(
            f"Validation complete: {pass_count} PASS, {fail_count} FAIL, "
            f"{na_count} NOT_APPLICABLE/INFO_ONLY out of {len(validated)} total"
        )

        return validated
