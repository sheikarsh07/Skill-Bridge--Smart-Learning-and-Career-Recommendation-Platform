"""Report aggregation and CSV / PDF generation service (independent of Flask)."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from modules.progress_reports import models
from modules.progress_reports.database import DbPathLike, STUDENT_ID_FIELD, init_db
from modules.progress_reports.progress_service import (
    ValidationError,
    get_dashboard_data,
    get_student_assessments,
    validate_student_id,
)

SUPPORTED_REPORT_FORMATS = ("html", "pdf", "csv")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build_student_report_data(
    student_id: str,
    db_path: DbPathLike = None,
    skill_gap_context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Assemble the complete learning summary, courses, and assessment history."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    dashboard = get_dashboard_data(
        clean_student_id,
        db_path=db_path,
        skill_gap_context=skill_gap_context,
    )
    assessments = get_student_assessments(clean_student_id, db_path=db_path)

    report: dict[str, Any] = {
        STUDENT_ID_FIELD: clean_student_id,
        "generated_at": _utc_now_iso(),
        "summary": {
            "total_courses": dashboard["total_courses"],
            "completed_courses": dashboard["completed_courses"],
            "ongoing_courses": dashboard["ongoing_courses"],
            "pending_courses": dashboard["pending_courses"],
            "overall_completion": dashboard["overall_completion"],
            "average_assessment_score": dashboard["average_assessment_score"],
            "total_assessments": dashboard["total_assessments"],
        },
        "courses": dashboard["course_progress"],
        "assessments": assessments,
    }
    if skill_gap_context is not None:
        report["skill_gap_context"] = skill_gap_context
    return report


def record_report_generation(
    student_id: str,
    report_format: str,
    report_data: dict[str, Any],
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Log a report generation event in ``progress_report_history``."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    fmt = report_format.strip().lower()
    if fmt not in SUPPORTED_REPORT_FORMATS:
        allowed = ", ".join(SUPPORTED_REPORT_FORMATS)
        raise ValidationError(f"Unsupported report format '{report_format}'. Use: {allowed}.")

    summary = report_data["summary"]
    return models.insert_report_history(
        student_id=clean_student_id,
        report_format=fmt,
        generated_at=report_data.get("generated_at", _utc_now_iso()),
        overall_completion=float(summary["overall_completion"]),
        average_score=float(summary["average_assessment_score"]),
        total_courses=int(summary["total_courses"]),
        total_assessments=int(summary["total_assessments"]),
        db_path=db_path,
    )


def get_report_history(
    student_id: str,
    db_path: DbPathLike = None,
) -> list[dict[str, Any]]:
    """Retrieve report generation history for a student."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    return models.fetch_report_history(clean_student_id, db_path=db_path)


def generate_csv_report(report_data: dict[str, Any]) -> bytes:
    """Serialize structured student report data into UTF-8 CSV bytes."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    summary = report_data["summary"]
    student_id = report_data[STUDENT_ID_FIELD]

    writer.writerow(["Skill Bridge - Student Progress Report"])
    writer.writerow(["Student ID", student_id])
    writer.writerow(["Generated At (UTC)", report_data["generated_at"]])
    writer.writerow([])

    writer.writerow(["Summary Metric", "Value"])
    writer.writerow(["Total Courses", summary["total_courses"]])
    writer.writerow(["Completed Courses", summary["completed_courses"]])
    writer.writerow(["Ongoing Courses", summary["ongoing_courses"]])
    writer.writerow(["Pending Courses", summary["pending_courses"]])
    writer.writerow(["Overall Completion (%)", f"{summary['overall_completion']:.2f}"])
    writer.writerow(["Average Assessment Score (%)", f"{summary['average_assessment_score']:.2f}"])
    writer.writerow(["Total Assessments", summary["total_assessments"]])
    writer.writerow([])

    skill_gap = report_data.get("skill_gap_context")
    if isinstance(skill_gap, dict):
        writer.writerow(["Skill Gap Alignment"])
        writer.writerow(["Target Role", skill_gap.get("target_role", "")])
        writer.writerow(["Coverage (%)", skill_gap.get("coverage_percentage", "")])
        writer.writerow(["Matched Skills", ", ".join(skill_gap.get("matched_skills", []))])
        writer.writerow(["Missing Skills", ", ".join(skill_gap.get("missing_skills", []))])
        writer.writerow([])

    writer.writerow(["Course Details"])
    writer.writerow([
        "Course ID",
        "Course Code",
        "Course Name",
        "Category",
        "Target Skill",
        "Completion (%)",
        "Status",
        "Assessments",
        "Average Score (%)",
        "Notes",
    ])
    for course in report_data["courses"]:
        writer.writerow([
            course["id"],
            course.get("course_code") or "",
            course["course_name"],
            course.get("category") or "",
            course.get("target_skill") or "",
            f"{float(course['completion_percentage']):.2f}",
            course["status"],
            course.get("assessment_count", 0),
            f"{float(course.get('average_score', 0.0)):.2f}",
            course.get("notes") or "",
        ])
    writer.writerow([])

    writer.writerow(["Assessment History"])
    writer.writerow([
        "Assessment ID",
        "Course Name",
        "Title",
        "Type",
        "Obtained Marks",
        "Total Marks",
        "Percentage (%)",
        "Date",
        "Remarks",
    ])
    for assessment in report_data["assessments"]:
        writer.writerow([
            assessment["id"],
            assessment.get("course_name", ""),
            assessment["assessment_title"],
            assessment.get("assessment_type", ""),
            f"{float(assessment['obtained_marks']):.2f}",
            f"{float(assessment['total_marks']):.2f}",
            f"{float(assessment['percentage']):.2f}",
            assessment["assessment_date"],
            assessment.get("remarks") or "",
        ])

    return buffer.getvalue().encode("utf-8")


def _status_color(status: str) -> colors.Color:
    if status == "Completed":
        return colors.HexColor("#0f766e")
    if status == "Ongoing":
        return colors.HexColor("#1d4ed8")
    return colors.HexColor("#64748b")


def generate_pdf_report(report_data: dict[str, Any]) -> bytes:
    """Render structured student progress report data into downloadable PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title=f"Skill Bridge Progress Report - {report_data[STUDENT_ID_FIELD]}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SBTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SBSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SBSection",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=12,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "SBCell",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=10.5,
        textColor=colors.HexColor("#1e293b"),
    )

    story: list[Any] = []
    student_id = report_data[STUDENT_ID_FIELD]
    summary = report_data["summary"]

    story.append(Paragraph("Skill Bridge &mdash; Student Progress Report", title_style))
    story.append(
        Paragraph(
            f"Student ID: <b>{escape(str(student_id))}</b> &nbsp;|&nbsp; "
            f"Generated (UTC): {escape(str(report_data['generated_at']))}",
            subtitle_style,
        )
    )

    # Summary table
    story.append(Paragraph("Learning Summary", section_style))
    summary_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Total Courses",
            str(summary["total_courses"]),
            "Overall Completion",
            f"{summary['overall_completion']:.2f}%",
        ],
        [
            "Completed Courses",
            str(summary["completed_courses"]),
            "Average Assessment Score",
            f"{summary['average_assessment_score']:.2f}%",
        ],
        [
            "Ongoing Courses",
            str(summary["ongoing_courses"]),
            "Total Assessments",
            str(summary["total_assessments"]),
        ],
        [
            "Pending Courses",
            str(summary["pending_courses"]),
            "",
            "",
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[4.8 * cm, 3.6 * cm, 5.2 * cm, 4.0 * cm])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(summary_table)

    # Optional Skill Gap context section
    skill_gap = report_data.get("skill_gap_context")
    if isinstance(skill_gap, dict):
        story.append(Paragraph("Skill Gap Context", section_style))
        matched_text = escape(", ".join(skill_gap.get("matched_skills", [])) or "None")
        missing_text = escape(", ".join(skill_gap.get("missing_skills", [])) or "None")
        sg_text = (
            f"<b>Target Role:</b> {escape(str(skill_gap.get('target_role', 'N/A')))} &nbsp;|&nbsp; "
            f"<b>Coverage:</b> {escape(str(skill_gap.get('coverage_percentage', 'N/A')))}%<br/>"
            f"<b>Matched Skills:</b> {matched_text}<br/>"
            f"<b>Missing Skills:</b> {missing_text}"
        )
        story.append(Paragraph(sg_text, cell_style))

    # Course details table
    story.append(Paragraph("Course Progress Details", section_style))
    courses = report_data["courses"]
    if courses:
        course_rows: list[list[Any]] = [
            ["Course", "Code", "Category", "Progress", "Status", "Avg Score"]
        ]
        status_commands: list[tuple[Any, ...]] = []
        for idx, course in enumerate(courses, start=1):
            course_rows.append(
                [
                    Paragraph(escape(str(course["course_name"])), cell_style),
                    course.get("course_code") or "-",
                    course.get("category") or "General",
                    f"{float(course['completion_percentage']):.1f}%",
                    course["status"],
                    f"{float(course.get('average_score', 0.0)):.1f}%",
                ]
            )
            status_commands.append(
                ("TEXTCOLOR", (4, idx), (4, idx), _status_color(course["status"]))
            )
            status_commands.append(("FONTNAME", (4, idx), (4, idx), "Helvetica-Bold"))

        course_table = Table(
            course_rows,
            colWidths=[5.8 * cm, 2.2 * cm, 3.0 * cm, 2.2 * cm, 2.4 * cm, 2.0 * cm],
            repeatRows=1,
        )
        course_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("ALIGN", (3, 1), (5, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
                + status_commands
            )
        )
        story.append(course_table)
    else:
        story.append(Paragraph("No courses recorded for this student yet.", cell_style))

    # Assessment history table
    story.append(Paragraph("Assessment History", section_style))
    assessments = report_data["assessments"]
    if assessments:
        assessment_rows: list[list[Any]] = [
            ["Date", "Course", "Assessment", "Type", "Marks", "Score"]
        ]
        for item in assessments:
            assessment_rows.append(
                [
                    item["assessment_date"],
                    Paragraph(escape(str(item.get("course_name", ""))), cell_style),
                    Paragraph(escape(str(item["assessment_title"])), cell_style),
                    item.get("assessment_type", "Quiz"),
                    f"{float(item['obtained_marks']):.1f}/{float(item['total_marks']):.1f}",
                    f"{float(item['percentage']):.1f}%",
                ]
            )
        assessment_table = Table(
            assessment_rows,
            colWidths=[2.3 * cm, 4.1 * cm, 4.6 * cm, 2.2 * cm, 2.4 * cm, 2.0 * cm],
            repeatRows=1,
        )
        assessment_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("ALIGN", (4, 1), (5, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(assessment_table)
    else:
        story.append(Paragraph("No assessments recorded for this student yet.", cell_style))

    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "Generated by Skill Bridge &mdash; Progress Tracking and Report Generation Module.",
            ParagraphStyle(
                "SBFooter",
                parent=styles["Normal"],
                fontSize=8,
                textColor=colors.HexColor("#64748b"),
            ),
        )
    )

    doc.build(story)
    return buffer.getvalue()
