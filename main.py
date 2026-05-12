"""
Pharma Compliance Data Extraction & Validation Pipeline

Entry point for the agentic pipeline that:
  1. Ingests a pharmaceutical QC/PQR report (PDF)
  2. Extracts tabular data via Agent 1 (Extraction Agent)
  3. Validates against compliance rules via Agent 2 (Validation Agent)
  4. Generates statistical analysis via Agent 3 (Analytical Agent)

Usage:
    python main.py                           # Uses default sample report
    python main.py --document path/to/report.pdf
    python main.py --document report.pdf --query "Extract stability data"
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table

import config
from models.schemas import PipelineOutput
from pipeline.graph import build_pipeline
from pipeline.state import PipelineState

# --- Logging setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[RichHandler(rich_tracebacks=True, show_time=False)],
)
logger = logging.getLogger(__name__)
console = Console()

# Default query from the assignment
DEFAULT_QUERY = (
    "Extract all tables containing numerical data related to Product Release "
    "Testing or Stability Studies. Validate the extracted values against "
    "predefined compliance ranges and provide a statistical summary."
)


def save_output(output: PipelineOutput, output_dir: Path):
    """Save pipeline output as JSON files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Full pipeline output
    full_path = output_dir / "pipeline_output.json"
    with open(full_path, "w") as f:
        json.dump(output.model_dump(exclude={"analytical_summary": {"parameter_statistics": {"values"}}}), f, indent=2, default=str)
    logger.info(f"Full output saved to {full_path}")

    # 2. Validation report (the primary deliverable)
    report_path = output_dir / "validation_report.json"
    report_data = [rec.model_dump() for rec in output.validation_report]
    with open(report_path, "w") as f:
        json.dump(report_data, f, indent=2, default=str)
    logger.info(f"Validation report saved to {report_path}")

    # 3. Analytical summary
    if output.analytical_summary:
        summary_path = output_dir / "analytical_summary.json"
        summary_data = output.analytical_summary.model_dump(exclude={"parameter_statistics": {"__all__": {"values"}}})
        with open(summary_path, "w") as f:
            json.dump(summary_data, f, indent=2, default=str)
        logger.info(f"Analytical summary saved to {summary_path}")


def print_summary(output: PipelineOutput):
    """Print a rich formatted summary to the console."""
    console.print()
    console.print(Panel.fit(
        "[bold cyan]Pharma Compliance Pipeline — Results Summary[/bold cyan]",
        border_style="cyan",
    ))

    # Document info
    console.print(f"\n[bold]Document:[/bold] {output.document_path}")
    if output.product_name:
        console.print(f"[bold]Product:[/bold] {output.product_name}")
    if output.batch_number:
        console.print(f"[bold]Batch:[/bold] {output.batch_number}")

    # Validation table
    if output.validation_report:
        table = Table(title="\n📋 Validation Report", show_lines=True)
        table.add_column("Section", style="dim", max_width=25)
        table.add_column("Parameter", style="bold")
        table.add_column("Value", justify="right")
        table.add_column("Range", justify="center")
        table.add_column("Status", justify="center")

        for rec in output.validation_report:
            status_style = {
                "PASS": "[bold green]✅ PASS[/bold green]",
                "FAIL": "[bold red]❌ FAIL[/bold red]",
                "NOT_APPLICABLE": "[dim]N/A[/dim]",
                "INFO_ONLY": "[dim yellow]ℹ️ INFO[/dim yellow]",
            }.get(rec.validation_status, rec.validation_status)

            table.add_row(
                rec.section_category,
                rec.parameter,
                str(rec.extracted_value),
                rec.compliance_range or "—",
                status_style,
            )

        console.print(table)

    # Analytical summary
    if output.analytical_summary:
        summary = output.analytical_summary
        console.print(f"\n[bold]📊 Analytical Summary:[/bold]")
        console.print(f"  Total parameters: {summary.total_parameters_checked}")
        console.print(f"  Pass: [green]{summary.pass_count}[/green]  |  "
                       f"Fail: [red]{summary.fail_count}[/red]  |  "
                       f"N/A: {summary.not_applicable_count}")
        console.print(f"  Pass rate: [bold cyan]{summary.pass_rate}%[/bold cyan]")

        if summary.insights:
            console.print(f"\n[bold]💡 Key Insights:[/bold]")
            for insight in summary.insights[:5]:
                console.print(f"  • {insight}")

        if summary.chart_paths:
            console.print(f"\n[bold]📈 Charts generated:[/bold]")
            for path in summary.chart_paths:
                console.print(f"  → {path}")

    # Errors
    if output.errors:
        console.print(f"\n[bold red]⚠️ Errors:[/bold red]")
        for err in output.errors:
            console.print(f"  • {err}")

    console.print()


def main():
    parser = argparse.ArgumentParser(
        description="Pharma Compliance Data Extraction & Validation Pipeline"
    )
    parser.add_argument(
        "--document", "-d",
        type=str,
        default=str(config.DATA_DIR / "sample_qc_report.pdf"),
        help="Path to the QC/PQR report PDF",
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        default=DEFAULT_QUERY,
        help="Extraction query",
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=str(config.OUTPUT_DIR),
        help="Output directory for reports and charts",
    )
    args = parser.parse_args()

    # Validate document exists
    doc_path = Path(args.document)
    if not doc_path.exists():
        console.print(f"[red]Error: Document not found: {doc_path}[/red]")
        console.print("[yellow]Hint: Run 'python scripts/generate_sample_pdf.py' to create a sample report.[/yellow]")
        sys.exit(1)

    # Validate API key
    if not config.GOOGLE_API_KEY:
        console.print("[red]Error: GOOGLE_API_KEY not set in .env file[/red]")
        console.print("[yellow]Hint: Copy .env.example to .env and add your API key.[/yellow]")
        sys.exit(1)

    console.print(Panel.fit(
        "[bold cyan]🔬 Pharma Compliance Agentic Pipeline[/bold cyan]\n"
        f"Document: {doc_path.name}\n"
        f"Model: {config.GEMINI_MODEL}",
        border_style="cyan",
    ))

    # Build and run the pipeline
    logger.info("Building LangGraph pipeline...")
    pipeline = build_pipeline()

    initial_state: PipelineState = {
        "document_path": str(doc_path),
        "query": args.query,
        "errors": [],
    }

    logger.info("Starting pipeline execution...")
    start_time = datetime.now()

    result = pipeline.invoke(initial_state)

    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"Pipeline completed in {elapsed:.1f}s")

    # Build output model
    output = PipelineOutput(
        document_path=str(doc_path),
        query=args.query,
        product_name=result.get("product_name"),
        batch_number=result.get("batch_number"),
        extracted_records=result.get("extracted_records", []),
        validation_report=result.get("validated_records", []),
        analytical_summary=result.get("analytical_summary"),
        errors=result.get("errors", []),
    )

    # Save outputs
    save_output(output, Path(args.output_dir))

    # Print summary
    print_summary(output)


if __name__ == "__main__":
    main()
