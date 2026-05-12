"""
Value normalizer for raw PDF cell values.

Strips footnote markers, handles Q.S. / Nil / N.A.,
and classifies each value as numeric, categorical, or non-applicable.
"""

import re
from typing import Optional
from models.schemas import NormalizedValue


# Patterns that indicate the value is not numerically meaningful
NON_APPLICABLE_TOKENS = {
    "q.s.", "qs", "nil", "n/a", "n.a.", "n.t.", "not tested",
    "not applicable", "-", "—", "–", "",
}

CATEGORICAL_TOKENS = {
    "complies", "conform", "conforms", "pass", "passes",
    "no change", "white", "off-white", "light brown",
    "acceptable", "within limit", "meets specification",
}

# Regex: footnote markers at the end of a value
FOOTNOTE_PATTERN = re.compile(r"([*@#†‡§]+)$")

# Regex: extract leading/embedded number from a string
NUMBER_PATTERN = re.compile(r"^[<>≤≥]?\s*(-?\d+\.?\d*)")


def normalize_value(raw: str) -> NormalizedValue:
    """
    Clean a raw PDF cell value and classify it.

    Examples:
        "13.868*"  → numeric, cleaned=13.868, markers=["*"]
        "Q.S."     → non_applicable
        "Nil"      → non_applicable
        "Complies" → categorical
        "99.5"     → numeric, cleaned=99.5
        "< 0.10"   → numeric, cleaned=0.10
    """
    stripped = raw.strip()

    # --- Check non-applicable ---
    if stripped.lower() in NON_APPLICABLE_TOKENS:
        return NormalizedValue(
            raw_value=raw,
            cleaned_value=None,
            footnote_markers=[],
            value_type="non_applicable",
        )

    # --- Check categorical ---
    if stripped.lower() in CATEGORICAL_TOKENS:
        return NormalizedValue(
            raw_value=raw,
            cleaned_value=None,
            footnote_markers=[],
            value_type="categorical",
        )

    # --- Strip footnote markers ---
    markers = []
    match = FOOTNOTE_PATTERN.search(stripped)
    if match:
        markers = list(match.group(1))
        stripped = stripped[: match.start()].strip()

    # --- Try to extract a numeric value ---
    num_match = NUMBER_PATTERN.match(stripped)
    if num_match:
        try:
            cleaned = float(num_match.group(1))
            return NormalizedValue(
                raw_value=raw,
                cleaned_value=cleaned,
                footnote_markers=markers,
                value_type="numeric",
            )
        except ValueError:
            pass

    # --- Fallback: try direct float conversion ---
    try:
        cleaned = float(stripped.replace(",", ""))
        return NormalizedValue(
            raw_value=raw,
            cleaned_value=cleaned,
            footnote_markers=markers,
            value_type="numeric",
        )
    except ValueError:
        pass

    # --- If all else fails, treat as categorical ---
    return NormalizedValue(
        raw_value=raw,
        cleaned_value=None,
        footnote_markers=markers,
        value_type="categorical",
    )
