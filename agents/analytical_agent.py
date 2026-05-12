"""
Agent 3 — Analytical Agent (Data Analyst)

Responsibilities:
  - Receives validated records from Agent 2
  - Computes statistical summaries (mean, median, std, Cpk)
  - Generates charts via chart_generator service
  - Provides pharmacological insights via LLM
"""

import logging
from collections import defaultdict
from typing import Dict, List, Optional

import numpy as np
import google.generativeai as genai

import config
from knowledge.compliance_rules import find_matching_rule
from models.schemas import AnalyticalSummary, ParameterStatistics, ValidatedRecord
from services.chart_generator import (
    generate_compliance_chart,
    generate_cpk_chart,
    generate_parameter_histogram,
)

logger = logging.getLogger(__name__)


class AnalyticalAgent:
    """Agent 3: Performs statistical analysis and generates visualizations."""

    def __init__(self):
        genai.configure(api_key=config.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel(
            config.GEMINI_MODEL,
            generation_config=genai.GenerationConfig(temperature=0.3),
        )
        logger.info("AnalyticalAgent initialized")

    def _compute_statistics(
        self, records: List[ValidatedRecord]
    ) -> List[ParameterStatistics]:
        """Compute per-parameter statistics from validated records."""
        # Group numeric values by parameter
        param_values: Dict[str, List[float]] = defaultdict(list)
        param_sections: Dict[str, str] = {}

        for rec in records:
            if rec.validation_status in ("PASS", "FAIL"):
                try:
                    val = float(rec.extracted_value)
                    param_values[rec.parameter].append(val)
                    param_sections[rec.parameter] = rec.section_category
                except (ValueError, TypeError):
                    continue

        stats_list = []
        for param, values in param_values.items():
            arr = np.array(values)
            section = param_sections.get(param, "Other")
            rule = find_matching_rule(section, param)

            # Compute Cpk if we have spec limits and enough data
            cpk = None
            if rule and len(values) >= 2:
                std = float(np.std(arr, ddof=1))
                if std > 0:
                    mean = float(np.mean(arr))
                    usl = rule.max_value
                    lsl = rule.min_value
                    cpk_values = []
                    if usl is not None:
                        cpk_values.append((usl - mean) / (3 * std))
                    if lsl is not None:
                        cpk_values.append((mean - lsl) / (3 * std))
                    if cpk_values:
                        cpk = min(cpk_values)

            stats = ParameterStatistics(
                parameter=param,
                count=len(values),
                mean=round(float(np.mean(arr)), 4) if values else None,
                median=round(float(np.median(arr)), 4) if values else None,
                std_dev=round(float(np.std(arr, ddof=1)), 4) if len(values) >= 2 else None,
                min_val=round(float(np.min(arr)), 4) if values else None,
                max_val=round(float(np.max(arr)), 4) if values else None,
                cpk=round(cpk, 4) if cpk is not None else None,
                values=values,
            )
            stats_list.append(stats)

        return stats_list

    def _generate_charts(
        self, records: List[ValidatedRecord], stats: List[ParameterStatistics]
    ) -> List[str]:
        """Generate all charts and return file paths."""
        chart_paths = []

        # 1. Compliance summary chart
        pass_c = sum(1 for r in records if r.validation_status == "PASS")
        fail_c = sum(1 for r in records if r.validation_status == "FAIL")
        na_c = sum(1 for r in records if r.validation_status in ("NOT_APPLICABLE", "INFO_ONLY"))

        path = generate_compliance_chart(pass_c, fail_c, na_c)
        if path:
            chart_paths.append(path)

        # 2. Histograms for parameters with enough data
        for s in stats:
            if s.count >= 3 and s.values:
                section = "Other"
                for rec in records:
                    if rec.parameter == s.parameter:
                        section = rec.section_category
                        break
                rule = find_matching_rule(section, s.parameter)
                path = generate_parameter_histogram(
                    s.parameter,
                    s.values,
                    spec_min=rule.min_value if rule else None,
                    spec_max=rule.max_value if rule else None,
                )
                if path:
                    chart_paths.append(path)

        # 3. Cpk chart
        cpk_data = {s.parameter: s.cpk for s in stats if s.cpk is not None}
        if cpk_data:
            path = generate_cpk_chart(cpk_data)
            if path:
                chart_paths.append(path)

        return chart_paths

    def _generate_insights(
        self,
        records: List[ValidatedRecord],
        stats: List[ParameterStatistics],
    ) -> List[str]:
        """Use LLM to generate pharmacological insights from the data."""
        # Build a text summary for the LLM
        summary_lines = []
        for s in stats:
            line = f"- {s.parameter}: n={s.count}, mean={s.mean}, std={s.std_dev}, Cpk={s.cpk}"
            summary_lines.append(line)

        fail_records = [r for r in records if r.validation_status == "FAIL"]
        fail_summary = "\n".join(
            f"- {r.parameter}: value={r.extracted_value}, range={r.compliance_range}"
            for r in fail_records
        ) or "None"

        prompt = f"""Based on the following pharmaceutical QC validation results, provide 3-5 key insights:

STATISTICAL SUMMARY:
{chr(10).join(summary_lines)}

FAILED PARAMETERS:
{fail_summary}

TOTAL: {len(records)} parameters checked, {len(fail_records)} failed.

Provide insights about:
1. Overall batch quality assessment
2. Any parameters at risk (close to specification limits)
3. Process capability assessment (based on Cpk values)
4. Pharmacological implications of any failures
5. Recommendations for quality improvement

Return your insights as a JSON array of strings.
"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            # Try to parse as JSON array
            if text.startswith("["):
                import json
                return json.loads(text)
            else:
                # Split by newlines if not JSON
                return [line.strip("- ").strip() for line in text.split("\n") if line.strip()]

        except Exception as e:
            logger.warning(f"LLM insight generation failed: {e}")
            return [
                f"Total parameters validated: {len(records)}",
                f"Pass rate: {sum(1 for r in records if r.validation_status == 'PASS')}/{len(records)}",
                f"Failed parameters: {len(fail_records)}",
            ]

    def analyze(self, records: List[ValidatedRecord]) -> AnalyticalSummary:
        """
        Perform full analysis on validated records.

        Args:
            records: Validated records from Agent 2.

        Returns:
            AnalyticalSummary with statistics, charts, and insights.
        """
        pass_count = sum(1 for r in records if r.validation_status == "PASS")
        fail_count = sum(1 for r in records if r.validation_status == "FAIL")
        na_count = sum(1 for r in records if r.validation_status in ("NOT_APPLICABLE", "INFO_ONLY"))
        total = len(records)

        # Compute statistics
        stats = self._compute_statistics(records)
        logger.info(f"Computed statistics for {len(stats)} parameters")

        # Generate charts
        chart_paths = self._generate_charts(records, stats)
        logger.info(f"Generated {len(chart_paths)} charts")

        # Generate insights
        insights = self._generate_insights(records, stats)
        logger.info(f"Generated {len(insights)} insights")

        return AnalyticalSummary(
            total_parameters_checked=total,
            pass_count=pass_count,
            fail_count=fail_count,
            not_applicable_count=na_count,
            pass_rate=round(pass_count / max(total - na_count, 1) * 100, 2),
            parameter_statistics=stats,
            chart_paths=chart_paths,
            insights=insights,
        )
