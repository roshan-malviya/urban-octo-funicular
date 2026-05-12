"""
Generate a realistic sample PQR (Product Quality Review) report PDF.

Creates a multi-page PDF with:
  - Cover page with product info
  - Section 3: Master Batch Formula (matching the actual sample)
  - Section 5: In-Process Controls
  - Section 6: Product Release Testing
  - Section 8: Stability Studies

This provides realistic test data for the pipeline.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

import config


def build_pdf():
    output_path = config.DATA_DIR / "sample_qc_report.pdf"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=25 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title2", parent=styles["Title"], fontSize=18, spaceAfter=12)
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=13, spaceBefore=18, spaceAfter=8)
    subheading_style = ParagraphStyle("SubHeading", parent=styles["Heading3"], fontSize=11, spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, spaceAfter=6)

    # Table styling
    tbl_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9e2f3")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ])

    elements = []

    # ================================================================
    # COVER PAGE
    # ================================================================
    elements.append(Spacer(1, 1 * inch))
    elements.append(Paragraph("PRODUCT QUALITY REVIEW", title_style))
    elements.append(Spacer(1, 0.3 * inch))

    cover_data = [
        ["PQR No.", "PQR:CAAHH:24"],
        ["Product Name", "CYAMEMAZINE TABLETS 40mg"],
        ["Generic Name", "Amlodipine & Olmesartan Medoxomil Tablets"],
        ["Batch Number", "OEDG021"],
        ["Batch Size", "1,000,000 Tablets"],
        ["Mfg. Date", "01-Mar-2023"],
        ["Exp. Date", "01-Feb-2026"],
        ["Manufacturer", "AI Labs 2"],
        ["Review Period", "March 2023 – March 2024"],
    ]
    cover_tbl = Table(cover_data, colWidths=[150, 300])
    cover_tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#d9e2f3")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(cover_tbl)
    elements.append(PageBreak())

    # ================================================================
    # SECTION 3: MASTER BATCH FORMULA
    # ================================================================
    elements.append(Paragraph("3.0 Review of Master Batch Formula & Master Documents", heading_style))
    elements.append(Paragraph(
        "Review of Master Formula Records (MFRs), Batch Manufacturing Records (BMRs), "
        "Master Packing Records (MPRs), Batch Packing Records (BPRs) and Finished Product "
        "Specification (FPS).", body_style
    ))

    elements.append(Paragraph("3.1 List of batches with details:", subheading_style))
    batch_data = [
        ["Sr.No.", "Batch No.", "Batch Size", "Pack Size", "MFR No.", "Mfg. Date", "Exp. Date"],
        ["1", "OEDG021", "1,000,000\nTablets", "Bottle pack of\n30's count", "MFR2:AIDHG:U\nS02/R3", "01-Mar-23", "01-Feb-26"],
    ]
    batch_tbl = Table(batch_data, colWidths=[40, 65, 70, 80, 80, 65, 65])
    batch_tbl.setStyle(tbl_style)
    elements.append(batch_tbl)

    elements.append(Paragraph("3.2 Review of Master Batch Formula:", subheading_style))
    formula_data = [
        ["Sr. No.", "Pharmaceutical Ingredient", "Grade", "Item Code", "Overages(%)", "Input qty\nper tablet (mg)", "Qty for batch\n(kg)"],
        ["1", "Opadry II Brown\n85F565047, IH", "IH", "100R0221O230", "30%", "6.000", "7.800@"],
        ["2", "Amlodipine Besylate USP", "USP", "100R3221A019", "Nil", "13.868", "13.868*"],
        ["3", "Olmesartan Medoxomil\n(Micronised) USP", "USP", "100R3221O047", "Nil", "40.000", "40.000*"],
        ["4", "Purified Water", "USP", "100R3PWATER1", "30%", "Q.S.", "70.200@"],
        ["5", "Croscarmellose Sodium\n(Ac-di-sol SD711), USPNF", "USPNF", "100R5200C132", "Nil", "3.000", "3.000"],
        ["6", "Magnesium Stearate, USPNF", "USPNF", "100R5200M271", "Nil", "0.400", "0.400"],
        ["7", "Pregelatinised starch\n(Starch 1500), USPNF", "USPNF", "100R5200P044", "Nil", "84.132", "84.132*"],
        ["8", "Croscarmellose Sodium\n(Ac-di-sol SD711)", "USPNF", "100R5201C132", "Nil", "3.000", "3.000"],
        ["9", "Silicified Microcrystalline\nCellulose (Prosolv SMCC 90)", "USPNF", "100R5201S190", "Nil", "55.000", "55.000"],
        ["10", "Silicified Microcrystalline\nCellulose (Prosolv SMCC 90),\nUSPNF", "USPNF", "100R5202S190", "Nil", "55.000", "55.000"],
    ]
    formula_tbl = Table(formula_data, colWidths=[35, 120, 45, 85, 55, 70, 70])
    formula_tbl.setStyle(tbl_style)
    elements.append(formula_tbl)
    elements.append(PageBreak())

    # ================================================================
    # SECTION 5: IN-PROCESS CONTROLS
    # ================================================================
    elements.append(Paragraph("5.0 In-Process Controls", heading_style))
    elements.append(Paragraph(
        "The following in-process control tests were performed during the manufacturing "
        "of the batch to ensure compliance with predefined specifications.", body_style
    ))

    elements.append(Paragraph("5.1 Compression Parameters:", subheading_style))
    ipc_data = [
        ["Sr. No.", "Parameter", "Specification", "Batch OEDG021\nResult", "Status"],
        ["1", "Average Weight", "200 ± 10 mg\n(190-210 mg)", "198.5 mg", "Complies"],
        ["2", "Weight Variation", "±5% of avg wt", "+2.1%\n-1.8%", "Complies"],
        ["3", "Hardness", "4.0 – 10.0 kp", "6.8 kp", "Complies"],
        ["4", "Thickness", "3.0 – 6.0 mm", "4.2 mm", "Complies"],
        ["5", "Friability", "NMT 1.0%", "0.32%", "Complies"],
        ["6", "Disintegration Time", "NMT 30 min", "8 min", "Complies"],
    ]
    ipc_tbl = Table(ipc_data, colWidths=[40, 100, 100, 90, 70])
    ipc_tbl.setStyle(tbl_style)
    elements.append(ipc_tbl)
    elements.append(PageBreak())

    # ================================================================
    # SECTION 6: PRODUCT RELEASE TESTING
    # ================================================================
    elements.append(Paragraph("6.0 Product Release Testing", heading_style))
    elements.append(Paragraph(
        "Finished product testing was conducted on the batch as per the approved "
        "test methods and specifications. All results were found within acceptable limits.", body_style
    ))

    elements.append(Paragraph("6.1 Finished Product Analysis — Batch OEDG021:", subheading_style))
    release_data = [
        ["Sr. No.", "Test Parameter", "Specification", "Result", "Status"],
        ["1", "Description", "Light brown, round,\nfilm-coated tablets", "Light brown, round,\nfilm-coated tablets", "Complies"],
        ["2", "Identification (HPLC)", "Retention time of\nsample matches std", "Matches", "Complies"],
        ["3", "Assay – Amlodipine", "98.0% – 102.0%", "99.8%", "Complies"],
        ["4", "Assay – Olmesartan", "98.0% – 102.0%", "100.3%", "Complies"],
        ["5", "Dissolution – Amlodipine\n(Q = 80% in 30 min)", "NLT 80% (Q)", "95.2%", "Complies"],
        ["6", "Dissolution – Olmesartan\n(Q = 80% in 30 min)", "NLT 80% (Q)", "92.7%", "Complies"],
        ["7", "Uniformity of\nDosage Units (AV)", "NMT 15.0", "3.8", "Complies"],
        ["8", "Water Content (KF)", "NMT 2.0%", "0.85%", "Complies"],
        ["9", "Friability", "NMT 1.0%", "0.28%", "Complies"],
        ["10", "Hardness", "4.0 – 10.0 kp", "7.1 kp", "Complies"],
        ["11", "Related Substances\n- Total Impurities", "NMT 2.0%", "0.42%", "Complies"],
        ["12", "Related Substances\n- Largest Unknown", "NMT 0.5%", "0.11%", "Complies"],
    ]
    release_tbl = Table(release_data, colWidths=[40, 110, 100, 100, 60])
    release_tbl.setStyle(tbl_style)
    elements.append(release_tbl)

    elements.append(Paragraph(
        "All finished product test results for Batch OEDG021 comply with the approved "
        "specifications. The batch is recommended for release.", body_style
    ))
    elements.append(PageBreak())

    # ================================================================
    # SECTION 8: STABILITY STUDIES
    # ================================================================
    elements.append(Paragraph("8.0 Stability Studies", heading_style))
    elements.append(Paragraph(
        "Accelerated and long-term stability studies were conducted as per ICH guidelines "
        "Q1A(R2). Samples were stored at 40°C/75% RH (accelerated) and 25°C/60% RH (long-term).", body_style
    ))

    elements.append(Paragraph("8.1 Accelerated Stability Data (40°C / 75% RH):", subheading_style))
    stability_acc_data = [
        ["Test Parameter", "Specification", "Initial", "1 Month", "2 Months", "3 Months", "6 Months"],
        ["Description", "No change", "Complies", "Complies", "Complies", "Complies", "Complies"],
        ["Assay –\nAmlodipine (%)", "95.0 – 105.0%", "99.8", "99.5", "99.1", "98.7", "98.2"],
        ["Assay –\nOlmesartan (%)", "95.0 – 105.0%", "100.3", "100.1", "99.8", "99.5", "99.0"],
        ["Dissolution –\nAmlodipine (%)", "NLT 75%", "95.2", "94.8", "93.5", "92.1", "90.5"],
        ["Dissolution –\nOlmesartan (%)", "NLT 75%", "92.7", "92.3", "91.8", "90.9", "89.2"],
        ["Impurity –\nTotal (%)", "NMT 2.0%", "0.42", "0.48", "0.55", "0.63", "0.78"],
        ["Impurity –\nIndividual (%)", "NMT 0.5%", "0.11", "0.13", "0.15", "0.18", "0.22"],
        ["Water\nContent (%)", "NMT 3.0%", "0.85", "0.92", "1.05", "1.18", "1.35"],
    ]
    stab_acc_tbl = Table(stability_acc_data, colWidths=[80, 70, 55, 55, 55, 55, 55])
    stab_acc_tbl.setStyle(tbl_style)
    elements.append(stab_acc_tbl)

    elements.append(Spacer(1, 15))
    elements.append(Paragraph("8.2 Long-Term Stability Data (25°C / 60% RH):", subheading_style))
    stability_lt_data = [
        ["Test Parameter", "Specification", "Initial", "3 Months", "6 Months", "9 Months", "12 Months"],
        ["Description", "No change", "Complies", "Complies", "Complies", "Complies", "Complies"],
        ["Assay –\nAmlodipine (%)", "95.0 – 105.0%", "99.8", "99.7", "99.5", "99.3", "99.1"],
        ["Assay –\nOlmesartan (%)", "95.0 – 105.0%", "100.3", "100.2", "100.0", "99.8", "99.6"],
        ["Dissolution –\nAmlodipine (%)", "NLT 75%", "95.2", "95.0", "94.7", "94.3", "93.8"],
        ["Dissolution –\nOlmesartan (%)", "NLT 75%", "92.7", "92.5", "92.2", "91.8", "91.3"],
        ["Impurity –\nTotal (%)", "NMT 2.0%", "0.42", "0.44", "0.47", "0.50", "0.54"],
        ["Impurity –\nIndividual (%)", "NMT 0.5%", "0.11", "0.12", "0.13", "0.14", "0.15"],
        ["Water\nContent (%)", "NMT 3.0%", "0.85", "0.88", "0.92", "0.96", "1.02"],
    ]
    stab_lt_tbl = Table(stability_lt_data, colWidths=[80, 70, 55, 55, 55, 55, 55])
    stab_lt_tbl.setStyle(tbl_style)
    elements.append(stab_lt_tbl)

    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        "All stability parameters remain within specifications throughout the study duration. "
        "No significant trends of degradation observed. Shelf life of 36 months is supported "
        "by the stability data.", body_style
    ))
    elements.append(PageBreak())

    # ================================================================
    # SECTION 10: CONCLUSION
    # ================================================================
    elements.append(Paragraph("10.0 Conclusion and Recommendations", heading_style))
    elements.append(Paragraph(
        "Based on the comprehensive review of manufacturing data, in-process controls, "
        "finished product testing, and stability studies, the following conclusions are drawn:",
        body_style
    ))
    elements.append(Paragraph("• All manufacturing parameters were within specification.", body_style))
    elements.append(Paragraph("• In-process control results comply with predefined limits.", body_style))
    elements.append(Paragraph("• Finished product testing results meet all release specifications.", body_style))
    elements.append(Paragraph("• Stability data supports the assigned shelf life of 36 months.", body_style))
    elements.append(Paragraph(
        "• No deviations, OOS results, or complaints were reported for this batch.",
        body_style
    ))
    elements.append(Spacer(1, 0.3 * inch))
    elements.append(Paragraph(
        "<b>Recommendation:</b> Batch OEDG021 of CYAMEMAZINE TABLETS 40mg is recommended "
        "for continued commercial distribution.",
        body_style
    ))

    # Build the PDF
    doc.build(elements)
    print(f"✅ Sample PDF generated: {output_path}")
    return str(output_path)


if __name__ == "__main__":
    build_pdf()
