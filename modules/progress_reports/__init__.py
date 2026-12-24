"""Module 4: Progress Tracking and Report Generation package.

Public exports for integration by other Skill Bridge modules:
    - progress_reports_bp (Flask Blueprint)
    - init_db, get_db_path, STUDENT_ID_FIELD
    - add_course, get_student_courses, update_course_progress, delete_course
    - add_assessment, get_student_assessments
    - get_dashboard_data, list_students
    - determine_course_status, calculate_overall_progress
    - calculate_percentage, calculate_average_assessment_score
    - build_student_report_data, generate_csv_report, generate_pdf_report
    - get_report_history, record_report_generation
"""

from __future__ import annotations

from modules.progress_reports.database import (
    DEFAULT_DB_PATH,
    STUDENT_ID_FIELD,
    get_db_path,
    init_db,
)
from modules.progress_reports.progress_service import (
    ValidationError,
    add_assessment,
    add_course,
    build_dashboard_summary,
    calculate_average_assessment_score,
    calculate_overall_progress,
    calculate_percentage,
    delete_course,
    determine_course_status,
    get_course_by_id,
    get_dashboard_data,
    get_student_assessments,
    get_student_courses,
    list_students,
    update_course_progress,
)
from modules.progress_reports.report_service import (
    build_student_report_data,
    generate_csv_report,
    generate_pdf_report,
    get_report_history,
    record_report_generation,
)
from modules.progress_reports.routes import progress_reports_bp

__all__ = [
    "DEFAULT_DB_PATH",
    "STUDENT_ID_FIELD",
    "ValidationError",
    "add_assessment",
    "add_course",
    "build_dashboard_summary",
    "build_student_report_data",
    "calculate_average_assessment_score",
    "calculate_overall_progress",
    "calculate_percentage",
    "delete_course",
    "determine_course_status",
    "generate_csv_report",
    "generate_pdf_report",
    "get_course_by_id",
    "get_dashboard_data",
    "get_db_path",
    "get_report_history",
    "get_student_assessments",
    "get_student_courses",
    "init_db",
    "list_students",
    "progress_reports_bp",
    "record_report_generation",
    "update_course_progress",
]
