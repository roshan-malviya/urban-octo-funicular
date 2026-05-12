"""
Compliance rules knowledge base for Agent 2 (Validation Agent).

This module defines pharmaceutical QC compliance ranges organized by
document section.  Each rule maps a QC parameter to its acceptable
range, unit, and validation type.

The rules are also injected into Agent 1 prompts so that the
Extraction Agent knows which parameters to look for.
"""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel


class ComplianceRule(BaseModel):
    """A single compliance rule for a QC parameter."""
    parameter: str
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    unit: str = ""
    rule_type: Literal["numeric_range", "lower_bound", "upper_bound", "categorical"] = "numeric_range"
    valid_values: Optional[List[str]] = None  # For categorical rules
    description: str = ""  # Human-readable rule for LLM context

    def check(self, value) -> tuple[bool, str]:
        """
        Validate a value against this rule.

        Returns:
            (is_pass, explanation)
        """
        if self.rule_type == "categorical":
            if self.valid_values is None:
                return True, "No categorical values defined"
            str_val = str(value).strip()
            passed = any(v.lower() in str_val.lower() for v in self.valid_values)
            return passed, (
                f"Value '{str_val}' matches allowed values"
                if passed
                else f"Value '{str_val}' not in {self.valid_values}"
            )

        # Numeric checks
        try:
            num = float(value)
        except (TypeError, ValueError):
            return False, f"Cannot convert '{value}' to a number for numeric rule"

        if self.rule_type == "numeric_range":
            lo = self.min_value if self.min_value is not None else float("-inf")
            hi = self.max_value if self.max_value is not None else float("inf")
            passed = lo <= num <= hi
            return passed, (
                f"{num} is within [{lo}, {hi}] {self.unit}"
                if passed
                else f"{num} is OUTSIDE [{lo}, {hi}] {self.unit}"
            )

        if self.rule_type == "lower_bound":
            lo = self.min_value if self.min_value is not None else 0.0
            passed = num >= lo
            return passed, (
                f"{num} >= {lo} {self.unit}"
                if passed
                else f"{num} < {lo} {self.unit} (below minimum)"
            )

        if self.rule_type == "upper_bound":
            hi = self.max_value if self.max_value is not None else float("inf")
            passed = num <= hi
            return passed, (
                f"{num} <= {hi} {self.unit}"
                if passed
                else f"{num} > {hi} {self.unit} (above maximum)"
            )

        return True, "Unknown rule type — defaulting to PASS"

    def range_str(self) -> str:
        """Return a human-readable range string."""
        if self.rule_type == "categorical":
            return f"Must be one of: {self.valid_values}"
        if self.rule_type == "numeric_range":
            return f"{self.min_value}–{self.max_value} {self.unit}"
        if self.rule_type == "lower_bound":
            return f"≥ {self.min_value} {self.unit}"
        if self.rule_type == "upper_bound":
            return f"≤ {self.max_value} {self.unit}"
        return "N/A"


# ===================================================================
#  COMPLIANCE RULES KNOWLEDGE BASE
# ===================================================================

COMPLIANCE_RULES: Dict[str, List[ComplianceRule]] = {

    # --- Section: Master Batch Formula ---
    "Master Batch Formula": [
        ComplianceRule(
            parameter="Overages",
            min_value=0.0, max_value=30.0, unit="%",
            rule_type="upper_bound",
            description="Overages should not exceed 30% as per SOP",
        ),
        ComplianceRule(
            parameter="Grade",
            rule_type="categorical",
            valid_values=["USP", "USPNF", "IH", "BP", "IP", "EP", "JP"],
            description="Ingredient grade must be a recognized pharmacopoeial standard",
        ),
    ],

    # --- Section: In-Process Controls ---
    "In-Process Controls": [
        ComplianceRule(
            parameter="Hardness",
            min_value=4.0, max_value=10.0, unit="kp",
            rule_type="numeric_range",
            description="Tablet hardness must be between 4.0–10.0 kp",
        ),
        ComplianceRule(
            parameter="Friability",
            max_value=1.0, unit="%",
            rule_type="upper_bound",
            description="Friability must not exceed 1.0%",
        ),
        ComplianceRule(
            parameter="Weight Variation",
            min_value=-5.0, max_value=5.0, unit="%",
            rule_type="numeric_range",
            description="Individual tablet weight must be within ±5% of average",
        ),
        ComplianceRule(
            parameter="Thickness",
            min_value=3.0, max_value=6.0, unit="mm",
            rule_type="numeric_range",
            description="Tablet thickness should be between 3.0–6.0 mm",
        ),
        ComplianceRule(
            parameter="Disintegration Time",
            max_value=30.0, unit="min",
            rule_type="upper_bound",
            description="Disintegration must complete within 30 minutes",
        ),
        ComplianceRule(
            parameter="Average Weight",
            min_value=190.0, max_value=210.0, unit="mg",
            rule_type="numeric_range",
            description="Average tablet weight should be 200 ± 10 mg",
        ),
    ],

    # --- Section: Product Release Testing ---
    "Product Release Testing": [
        ComplianceRule(
            parameter="Assay",
            min_value=98.0, max_value=102.0, unit="%",
            rule_type="numeric_range",
            description="Assay result must be between 98.0%–102.0% of label claim",
        ),
        ComplianceRule(
            parameter="Dissolution",
            min_value=80.0, unit="%",
            rule_type="lower_bound",
            description="Dissolution (Q value) must be not less than 80%",
        ),
        ComplianceRule(
            parameter="Uniformity of Dosage Units",
            max_value=15.0, unit="AV",
            rule_type="upper_bound",
            description="Acceptance Value for uniformity must not exceed 15.0",
        ),
        ComplianceRule(
            parameter="Water Content",
            max_value=2.0, unit="%",
            rule_type="upper_bound",
            description="Water content by KF must not exceed 2.0%",
        ),
        ComplianceRule(
            parameter="Friability",
            max_value=1.0, unit="%",
            rule_type="upper_bound",
            description="Friability must not exceed 1.0%",
        ),
        ComplianceRule(
            parameter="Hardness",
            min_value=4.0, max_value=10.0, unit="kp",
            rule_type="numeric_range",
            description="Tablet hardness must be between 4.0–10.0 kp",
        ),
        ComplianceRule(
            parameter="Related Substances - Total",
            max_value=2.0, unit="%",
            rule_type="upper_bound",
            description="Total related substances must not exceed 2.0%",
        ),
        ComplianceRule(
            parameter="Related Substances - Individual",
            max_value=0.5, unit="%",
            rule_type="upper_bound",
            description="Any individual unknown impurity must not exceed 0.5%",
        ),
        ComplianceRule(
            parameter="Description",
            rule_type="categorical",
            valid_values=["Complies", "White", "Light brown", "Conform", "Pass"],
            description="Physical description must comply with specification",
        ),
    ],

    # --- Section: Stability Studies ---
    "Stability Studies": [
        ComplianceRule(
            parameter="Assay",
            min_value=95.0, max_value=105.0, unit="%",
            rule_type="numeric_range",
            description="Stability assay must remain within 95.0%–105.0%",
        ),
        ComplianceRule(
            parameter="Dissolution",
            min_value=75.0, unit="%",
            rule_type="lower_bound",
            description="Dissolution during stability must not fall below 75%",
        ),
        ComplianceRule(
            parameter="Impurity - Total",
            max_value=2.0, unit="%",
            rule_type="upper_bound",
            description="Total impurities on stability must not exceed 2.0%",
        ),
        ComplianceRule(
            parameter="Impurity - Individual",
            max_value=0.5, unit="%",
            rule_type="upper_bound",
            description="Individual impurity on stability must not exceed 0.5%",
        ),
        ComplianceRule(
            parameter="Water Content",
            max_value=3.0, unit="%",
            rule_type="upper_bound",
            description="Water content on stability must not exceed 3.0%",
        ),
        ComplianceRule(
            parameter="Description",
            rule_type="categorical",
            valid_values=["Complies", "No change", "White", "Conform", "Pass"],
            description="Appearance should show no significant change on stability",
        ),
    ],
}


def get_rules_for_section(section_category: str) -> List[ComplianceRule]:
    """Retrieve compliance rules for a given section category."""
    return COMPLIANCE_RULES.get(section_category, [])


def find_matching_rule(section_category: str, parameter_name: str) -> Optional[ComplianceRule]:
    """
    Find the best matching compliance rule for a parameter.
    Uses case-insensitive substring matching for flexibility.
    """
    rules = get_rules_for_section(section_category)
    param_lower = parameter_name.lower()

    # Exact match first
    for rule in rules:
        if rule.parameter.lower() == param_lower:
            return rule

    # Substring match
    for rule in rules:
        if rule.parameter.lower() in param_lower or param_lower in rule.parameter.lower():
            return rule

    return None


def get_all_expected_parameters() -> Dict[str, List[str]]:
    """Return a dict of section → list of expected parameter names."""
    return {
        section: [r.parameter for r in rules]
        for section, rules in COMPLIANCE_RULES.items()
    }
