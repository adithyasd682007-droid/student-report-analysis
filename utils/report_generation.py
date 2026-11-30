"""Downloadable CSV and PDF academic report generation."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd


def dataframe_csv(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8-sig")


def create_pdf_report(analysis: dict[str, Any]) -> bytes:
    """Build a compact, print-ready PDF report with a chart and key tables."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("PDF export needs reportlab and matplotlib. Install requirements.txt first.") from exc

    output = BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm, topMargin=16 * mm, bottomMargin=16 * mm
    )
    navy = colors.HexColor("#172B45")
    blue = colors.HexColor("#246B8E")
    pale = colors.HexColor("#EEF4F7")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], textColor=navy, fontSize=22, leading=27, alignment=TA_LEFT, spaceAfter=4))
    styles.add(ParagraphStyle(name="SectionHead", parent=styles["Heading2"], textColor=navy, fontSize=12, leading=16, spaceBefore=11, spaceAfter=6))
    styles.add(ParagraphStyle(name="SmallBody", parent=styles["BodyText"], fontSize=8, leading=11))
    story = [
        Paragraph("Student Performance Analytics", styles["ReportTitle"]),
        Paragraph(f"Academic performance report · Generated {date.today().strftime('%B %d, %Y')}", styles["SmallBody"]),
        Spacer(1, 8 * mm),
    ]
    metrics = analysis["metrics"]
    summary_rows = [
        ["Students", "Class average", "Pass rate", "Failure rate", "Distinctions", "At risk"],
        [str(metrics["total_students"]), f"{metrics['class_average']:.1f}%", f"{metrics['pass_percentage']:.1f}%", f"{metrics['failure_percentage']:.1f}%", str(metrics["distinction_students"]), str(metrics["at_risk_students"])],
    ]
    story.append(_styled_table(summary_rows, navy, pale, widths=[28 * mm] * 6))

    chart_buffer = BytesIO()
    chart = analysis["subject_summary"]
    fig, ax = plt.subplots(figsize=(7.0, 2.7), facecolor="white")
    ax.barh(chart["Subject"], chart["Average_Marks"], color="#246B8E")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Average marks (%)")
    ax.invert_yaxis()
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color="#e6ebef")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(chart_buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    chart_buffer.seek(0)
    story.extend([Paragraph("Subject performance", styles["SectionHead"]), Image(chart_buffer, width=165 * mm, height=64 * mm)])

    ranked_toppers = analysis["toppers"]
    cutoff_rank = int(ranked_toppers.iloc[min(5, len(ranked_toppers)) - 1]["Rank"])
    toppers = ranked_toppers[ranked_toppers["Rank"] <= cutoff_rank]
    topper_rows = [["Rank", "Student ID", "Name", "Overall average", "Attendance"]]
    topper_rows += [
        [str(row.Rank), str(row.Student_ID), str(row.Name), f"{row.Overall_Average:.1f}%", f"{row.Attendance_Percentage:.1f}%"]
        for row in toppers.itertuples()
    ]
    story.extend([Paragraph("Top performers", styles["SectionHead"]), _styled_table(topper_rows, navy, pale, widths=[17 * mm, 28 * mm, 56 * mm, 33 * mm, 28 * mm])])

    distinction_rows = [["Student ID", "Name", "Overall average"]]
    distinction_rows += [
        [str(row.Student_ID), str(row.Name), f"{row.Overall_Average:.1f}%"]
        for row in analysis["distinctions"].sort_values("Overall_Average", ascending=False).itertuples()
    ]
    if len(distinction_rows) == 1:
        distinction_rows.append(["—", "No distinction students", "—"])
    story.extend([Paragraph("Distinction students", styles["SectionHead"]), _styled_table(distinction_rows, navy, pale, widths=[35 * mm, 75 * mm, 40 * mm])])

    failed = analysis["failed"]
    fail_rows = [["Failed students", "Most difficult subject", "At-risk students"], [str(len(failed)), analysis["most_difficult_subject"], str(metrics["at_risk_students"])]]
    story.extend([Paragraph("Support summary", styles["SectionHead"]), _styled_table(fail_rows, navy, pale, widths=[48 * mm, 62 * mm, 48 * mm])])

    failure_details = [["Student ID", "Name", "Failed subject(s)", "Average", "Reason"]]
    failure_details += [
        [str(row.Student_ID), str(row.Name), str(row.Failed_Subjects) or "—", f"{row.Overall_Average:.1f}%", Paragraph(escape(str(row.Failure_Reason)), styles["SmallBody"])]
        for row in failed.sort_values("Overall_Average").itertuples()
    ]
    if len(failure_details) == 1:
        failure_details.append(["—", "No failed students", "—", "—", "—"])
    story.extend([Paragraph("Failed student details", styles["SectionHead"]), _styled_table(failure_details, navy, pale, widths=[27 * mm, 36 * mm, 35 * mm, 20 * mm, 52 * mm])])

    subject_rows = [["Subject", "Average", "Pass rate", "Failures"]]
    subject_rows += [
        [str(row.Subject), f"{row.Average_Marks:.1f}%", f"{row.Pass_Percentage:.1f}%", str(row.Fail_Count)]
        for row in analysis["subject_summary"].itertuples()
    ]
    story.extend([Paragraph("Subject summary", styles["SectionHead"]), _styled_table(subject_rows, navy, pale, widths=[48 * mm, 35 * mm, 40 * mm, 35 * mm])])
    document.build(story)
    return output.getvalue()


def _styled_table(rows: list[list[str]], navy: Any, pale: Any, widths: list[Any]) -> Any:
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle

    table = Table(rows, colWidths=widths, repeatRows=1 if len(rows) > 1 else 0, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 1), (-1, -1), pale),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#25384A")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#dbe3e8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table

