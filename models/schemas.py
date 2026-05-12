"""
Pydantic schemas for all data models in the pipeline.
Defines structured types for extracted records, validated records,
analytical summaries, and the overall pipeline output.
"""

from typing import Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Value Normalization
# ---------------------------------------------------------------------------

class NormalizedValue(BaseModel):
    """Result of cleaning a raw cell value from a PDF table."""
    raw_value: str = Field(description="Original value as extracted from PDF")
    cleaned_value: Optional[float] = Field(default=None, description="Numeric value after stripping markers")
    footnote_markers: List[str] = Field(default_factory=list, description="Footnote markers found (*, @, #)")
    value_type: Literal["numeric", "categorical", "non_applicable"] = Field(
        description="Classification of the value"
    )


# ---------------------------------------------------------------------------
# Extraction Agent Output
# ---------------------------------------------------------------------------

class ExtractedRecord(BaseModel):
    """A single data point extracted by Agent 1 from the document."""
    section_heading: str = Field(description="Full section heading, e.g. '6.0 Product Release Testing'")
    section_category: str = Field(description="Mapped category: Master Batch Formula, In-Process Controls, Product Release Testing, Stability Studies")
    table_name: str = Field(description="Descriptive identifier for the source table")
    row_index: int = Field(description="Row number in original table (0-indexed)")
    parameter: str = Field(description="QC parameter name, e.g. 'Assay Result'")
    raw_value: str = Field(description="Value as it appears in the PDF")
    cleaned_value: Optional[float] = Field(default=None, description="Numeric value after normalization")
    value_type: Literal["numeric", "categorical", "non_applicable"] = Field(default="numeric")
    unit: Optional[str] = Field(default=None, description="Unit inferred from column header")
    column_header: str = Field(default="", description="Original column header for context")
    specification: Optional[str] = Field(default=None, description="Specification/limit from the document if present")


# ---------------------------------------------------------------------------
# Validation Agent Output
# ---------------------------------------------------------------------------

class ValidatedRecord(BaseModel):
    """A single validated data point produced by Agent 2."""
    section_heading: str
    section_category: str
    table_name: str
    parameter: str
    extracted_value: Union[float, str] = Field(description="The value being validated")
    unit: Optional[str] = None
    compliance_range: Optional[str] = Field(default=None, description="Rule used, e.g. '98.0%-102.0%'")
    validation_status: Literal["PASS", "FAIL", "NOT_APPLICABLE", "INFO_ONLY"] = Field(
        description="Outcome of compliance check"
    )
    validation_notes: str = Field(default="", description="Explanation for the status")
    rag_verified: bool = Field(default=False, description="Whether RAG re-check confirmed the value")
    rag_source_text: Optional[str] = Field(default=None, description="Retrieved chunk used for verification")


# ---------------------------------------------------------------------------
# Analytical Agent Output
# ---------------------------------------------------------------------------

class ParameterStatistics(BaseModel):
    """Statistical summary for one QC parameter."""
    parameter: str
    count: int
    mean: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    cpk: Optional[float] = None
    values: List[float] = Field(default_factory=list)


class AnalyticalSummary(BaseModel):
    """Complete analytical output from Agent 3."""
    total_parameters_checked: int = 0
    pass_count: int = 0
    fail_count: int = 0
    not_applicable_count: int = 0
    pass_rate: float = 0.0
    parameter_statistics: List[ParameterStatistics] = Field(default_factory=list)
    chart_paths: List[str] = Field(default_factory=list, description="Paths to generated chart images")
    insights: List[str] = Field(default_factory=list, description="Pharmacological / statistical insights")


# ---------------------------------------------------------------------------
# Full Pipeline Output
# ---------------------------------------------------------------------------

class PipelineOutput(BaseModel):
    """Top-level output of the entire pipeline run."""
    document_path: str
    query: str
    product_name: Optional[str] = None
    batch_number: Optional[str] = None
    extracted_records: List[ExtractedRecord] = Field(default_factory=list)
    validation_report: List[ValidatedRecord] = Field(default_factory=list)
    analytical_summary: Optional[AnalyticalSummary] = None
    errors: List[str] = Field(default_factory=list)
