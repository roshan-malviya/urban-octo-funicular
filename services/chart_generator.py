"""
Chart generator for analytical output.

Creates matplotlib visualizations:
  - Compliance pass/fail bar chart
  - Parameter value histograms
  - Cpk visualization
  - Stability trend charts
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

import config

logger = logging.getLogger(__name__)

# Style configuration
plt.rcParams.update({
    "figure.facecolor": "#1a1a2e",
    "axes.facecolor": "#16213e",
    "axes.edgecolor": "#e94560",
    "axes.labelcolor": "#eee",
    "text.color": "#eee",
    "xtick.color": "#ccc",
    "ytick.color": "#ccc",
    "grid.color": "#333",
    "font.size": 10,
    "axes.titlesize": 13,
    "figure.titlesize": 15,
})


def generate_compliance_chart(
    pass_count: int,
    fail_count: int,
    not_applicable: int,
    output_path: Optional[str] = None,
) -> str:
    """Generate a pass/fail/NA bar chart."""
    if output_path is None:
        output_path = str(config.CHARTS_DIR / "compliance_summary.png")

    fig, ax = plt.subplots(figsize=(8, 5))

    categories = ["PASS", "FAIL", "NOT APPLICABLE"]
    values = [pass_count, fail_count, not_applicable]
    colors = ["#3fb950", "#e94560", "#8b949e"]

    bars = ax.bar(categories, values, color=colors, width=0.5, edgecolor="#333")

    # Add value labels on bars
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.3,
            str(val),
            ha="center", va="bottom", fontweight="bold", fontsize=14,
        )

    ax.set_title("Compliance Validation Summary", fontweight="bold", pad=15)
    ax.set_ylabel("Number of Parameters")
    ax.set_ylim(0, max(values) * 1.3 + 1)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()

    logger.info(f"Compliance chart saved to {output_path}")
    return output_path


def generate_parameter_histogram(
    parameter_name: str,
    values: List[float],
    spec_min: Optional[float] = None,
    spec_max: Optional[float] = None,
    output_path: Optional[str] = None,
) -> str:
    """Generate a histogram for a QC parameter with specification limits."""
    if output_path is None:
        safe_name = parameter_name.lower().replace(" ", "_").replace("/", "_")
        output_path = str(config.CHARTS_DIR / f"{safe_name}_histogram.png")

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.hist(values, bins=max(5, len(values) // 2), color="#58a6ff",
            edgecolor="#1a1a2e", alpha=0.85)

    # Add spec limits
    if spec_min is not None:
        ax.axvline(spec_min, color="#e94560", linestyle="--", linewidth=2,
                    label=f"LSL = {spec_min}")
    if spec_max is not None:
        ax.axvline(spec_max, color="#e94560", linestyle="--", linewidth=2,
                    label=f"USL = {spec_max}")

    # Add mean line
    if values:
        mean_val = np.mean(values)
        ax.axvline(mean_val, color="#3fb950", linestyle="-", linewidth=2,
                    label=f"Mean = {mean_val:.2f}")

    ax.set_title(f"{parameter_name} Distribution", fontweight="bold", pad=15)
    ax.set_xlabel("Value")
    ax.set_ylabel("Frequency")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()

    logger.info(f"Histogram for '{parameter_name}' saved to {output_path}")
    return output_path


def generate_cpk_chart(
    cpk_data: Dict[str, float],
    output_path: Optional[str] = None,
) -> str:
    """Generate a horizontal bar chart of Cpk values by parameter."""
    if output_path is None:
        output_path = str(config.CHARTS_DIR / "cpk_summary.png")

    if not cpk_data:
        logger.warning("No Cpk data to plot")
        return ""

    fig, ax = plt.subplots(figsize=(9, max(4, len(cpk_data) * 0.6)))

    params = list(cpk_data.keys())
    cpk_vals = list(cpk_data.values())

    # Color based on Cpk threshold (1.33 = capable, 1.0 = marginal)
    colors = []
    for v in cpk_vals:
        if v >= 1.33:
            colors.append("#3fb950")  # Green — capable
        elif v >= 1.0:
            colors.append("#d29922")  # Yellow — marginal
        else:
            colors.append("#e94560")  # Red — incapable

    bars = ax.barh(params, cpk_vals, color=colors, height=0.5, edgecolor="#333")

    # Reference lines
    ax.axvline(1.0, color="#d29922", linestyle="--", linewidth=1.5,
                label="Cpk = 1.0 (Minimum)")
    ax.axvline(1.33, color="#3fb950", linestyle="--", linewidth=1.5,
                label="Cpk = 1.33 (Target)")

    # Value labels
    for bar, val in zip(bars, cpk_vals):
        ax.text(
            bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2,
            f"{val:.2f}", ha="left", va="center", fontsize=10,
        )

    ax.set_title("Process Capability Index (Cpk)", fontweight="bold", pad=15)
    ax.set_xlabel("Cpk Value")
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(axis="x", alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()

    logger.info(f"Cpk chart saved to {output_path}")
    return output_path
