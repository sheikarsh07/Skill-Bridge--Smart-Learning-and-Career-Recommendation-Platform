"""Business logic for Progress Tracking (independent of Flask).

This module handles validation, status derivation, progress/score calculations,
and dashboard aggregation. It can be imported directly by other Skill Bridge
modules or tests without starting a Flask application.
"""

from __future__ import annotations

import math
import sqlite3
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

from modules.progress_reports import models
from modules.progress_reports.database import DbPathLike, STUDENT_ID_FIELD, init_db

STATUS_PENDING = "Pending"
STATUS_ONGOING = "Ongoing"
STATUS_COMPLETED = "Completed"

ALLOWED_ASSESSMENT_TYPES = (
    "Quiz",
    "Assignment",
    "Exam",
    "Project",
    "Lab",
    "Other",
)


class ValidationError(ValueError):
    """Raised when course or assessment input fails validation rules."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _normalize_text(value: Any, field_name: str, *, required: bool = False) -> str:
    if value is None:
        if required:
            raise ValidationError(f"{field_name} is required.")
        return ""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string.")
    cleaned = " ".join(value.strip().split())
    if required and not cleaned:
        raise ValidationError(f"{field_name} cannot be empty.")
    return cleaned


def _parse_finite_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a valid number.")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc
    if not math.isfinite(numeric):
        raise ValidationError(f"{field_name} must be a finite number.")
    return numeric


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def validate_student_id(student_id: Any) -> str:
    """Validate and normalize a student identifier."""
    cleaned = _normalize_text(student_id, STUDENT_ID_FIELD, required=True)
    if len(cleaned) > 64:
        raise ValidationError(f"{STUDENT_ID_FIELD} must be 64 characters or fewer.")
    return cleaned


def validate_completion_percentage(value: Any) -> float:
    """Validate a completion percentage in the closed interval [0, 100]."""
    pct = _parse_finite_float(value, "completion_percentage")
    if pct < 0.0 or pct > 100.0:
        raise ValidationError("completion_percentage must be between 0 and 100.")
    return round(pct, 2)


def validate_assessment_marks(
    obtained_marks: Any,
    total_marks: Any,
) -> tuple[float, float]:
    """Validate assessment marks ensuring 0 <= obtained <= total and total > 0."""
    obtained = _parse_finite_float(obtained_marks, "obtained_marks")
    total = _parse_finite_float(total_marks, "total_marks")
    if total <= 0.0:
        raise ValidationError("total_marks must be greater than 0.")
    if obtained < 0.0:
        raise ValidationError("obtained_marks cannot be negative.")
    if obtained > total:
        raise ValidationError("obtained_marks cannot exceed total_marks.")
    return round(obtained, 2), round(total, 2)


def validate_assessment_date(value: Any) -> str:
    """Validate an ISO YYYY-MM-DD assessment date or default to today (UTC)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return _today_iso()
    cleaned = _normalize_text(value, "assessment_date", required=True)
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError("assessment_date must use YYYY-MM-DD format.") from exc
    return parsed.isoformat()


# ---------------------------------------------------------------------------
# Pure calculation helpers (Flask & DB independent)
# ---------------------------------------------------------------------------


def determine_course_status(completion_percentage: float) -> str:
    """Automatically determine course status from completion percentage.

    Rules:
        - 0.0       -> 'Pending'
        - (0, 100)  -> 'Ongoing'
        - 100.0     -> 'Completed'
    """
    pct = validate_completion_percentage(completion_percentage)
    if pct == 0.0:
        return STATUS_PENDING
    if pct == 100.0:
        return STATUS_COMPLETED
    return STATUS_ONGOING


def calculate_percentage(obtained_marks: Any, total_marks: Any) -> float:
    """Validate marks and compute percentage rounded to 2 decimal places."""
    obtained, total = validate_assessment_marks(obtained_marks, total_marks)
    return round((obtained / total) * 100.0, 2)


def calculate_overall_progress(courses: Iterable[dict[str, Any]]) -> float:
    """Calculate mean completion percentage across a collection of courses."""
    course_list = list(courses)
    if not course_list:
        return 0.0
    total_pct = sum(float(course["completion_percentage"]) for course in course_list)
    return round(total_pct / len(course_list), 2)


def calculate_average_assessment_score(
    assessments: Iterable[dict[str, Any]],
) -> float:
    """Calculate mean assessment percentage across a collection of assessments."""
    assessment_list = list(assessments)
    if not assessment_list:
        return 0.0
    total_score = sum(float(item["percentage"]) for item in assessment_list)
    return round(total_score / len(assessment_list), 2)


def build_dashboard_summary(
    courses: list[dict[str, Any]],
    assessments: list[dict[str, Any]],
    student_id: str,
    skill_gap_context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Assemble dashboard metrics and enriched course-wise progress rows."""
    completed_courses = 0
    ongoing_courses = 0
    pending_courses = 0

    assessments_by_course: dict[int, list[dict[str, Any]]] = {}
    for assessment in assessments:
        cid = int(assessment["course_id"])
        assessments_by_course.setdefault(cid, []).append(assessment)

    course_progress: list[dict[str, Any]] = []
    for course in courses:
        status = course["status"]
        if status == STATUS_COMPLETED:
            completed_courses += 1
        elif status == STATUS_ONGOING:
            ongoing_courses += 1
        else:
            pending_courses += 1

        course_assessments = assessments_by_course.get(int(course["id"]), [])
        enriched = dict(course)
        enriched["assessment_count"] = len(course_assessments)
        enriched["average_score"] = calculate_average_assessment_score(course_assessments)
        course_progress.append(enriched)

    summary: dict[str, Any] = {
        STUDENT_ID_FIELD: student_id,
        "total_courses": len(courses),
        "completed_courses": completed_courses,
        "ongoing_courses": ongoing_courses,
        "pending_courses": pending_courses,
        "overall_completion": calculate_overall_progress(courses),
        "average_assessment_score": calculate_average_assessment_score(assessments),
        "total_assessments": len(assessments),
        "course_progress": course_progress,
    }

    if skill_gap_context is not None:
        summary["skill_gap_context"] = skill_gap_context

    return summary


# ---------------------------------------------------------------------------
# Service operations backed by module-local SQLite
# ---------------------------------------------------------------------------


def add_course(
    student_id: str,
    course_name: str,
    completion_percentage: Any = 0.0,
    *,
    course_code: Optional[str] = None,
    category: str = "General",
    target_skill: Optional[str] = None,
    notes: str = "",
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Validate and add a new course for a student."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    clean_name = _normalize_text(course_name, "course_name", required=True)
    clean_code = _normalize_text(course_code, "course_code") or None
    clean_category = _normalize_text(category, "category") or "General"
    clean_skill = _normalize_text(target_skill, "target_skill") or None
    clean_notes = _normalize_text(notes, "notes")
    pct = validate_completion_percentage(completion_percentage)
    status = determine_course_status(pct)
    timestamp = _utc_now_iso()

    try:
        return models.insert_course(
            student_id=clean_student_id,
            course_code=clean_code,
            course_name=clean_name,
            category=clean_category,
            target_skill=clean_skill,
            completion_percentage=pct,
            status=status,
            notes=clean_notes,
            created_at=timestamp,
            updated_at=timestamp,
            db_path=db_path,
        )
    except sqlite3.IntegrityError as exc:
        raise ValidationError(
            f"Course code '{clean_code}' already exists for student '{clean_student_id}'."
        ) from exc


def get_course_by_id(
    course_id: int,
    db_path: DbPathLike = None,
) -> Optional[dict[str, Any]]:
    """Retrieve a single course by its numeric ID."""
    init_db(db_path)
    return models.fetch_course_by_id(int(course_id), db_path=db_path)


def get_student_courses(
    student_id: str,
    db_path: DbPathLike = None,
) -> list[dict[str, Any]]:
    """Retrieve all courses for a given student."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    return models.fetch_courses_by_student(clean_student_id, db_path=db_path)


def update_course_progress(
    course_id: int,
    completion_percentage: Any,
    *,
    notes: Optional[str] = None,
    student_id: Optional[str] = None,
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Update a course's completion percentage and automatically recompute status."""
    init_db(db_path)
    existing = models.fetch_course_by_id(int(course_id), db_path=db_path)
    if existing is None:
        raise LookupError(f"Course with id {course_id} was not found.")
    if student_id is not None:
        clean_student_id = validate_student_id(student_id)
        if existing["student_id"] != clean_student_id:
            raise ValidationError("Course does not belong to the specified student.")

    pct = validate_completion_percentage(completion_percentage)
    status = determine_course_status(pct)
    clean_notes = None if notes is None else _normalize_text(notes, "notes")
    updated = models.update_course_record(
        course_id=int(course_id),
        completion_percentage=pct,
        status=status,
        notes=clean_notes,
        updated_at=_utc_now_iso(),
        db_path=db_path,
    )
    if updated is None:
        raise LookupError(f"Course with id {course_id} was not found.")
    return updated


def delete_course(
    course_id: int,
    *,
    student_id: Optional[str] = None,
    db_path: DbPathLike = None,
) -> bool:
    """Delete a course (and its assessments) for a student."""
    init_db(db_path)
    existing = models.fetch_course_by_id(int(course_id), db_path=db_path)
    if existing is None:
        return False
    if student_id is not None:
        clean_student_id = validate_student_id(student_id)
        if existing["student_id"] != clean_student_id:
            raise ValidationError("Course does not belong to the specified student.")
    return models.delete_course_record(int(course_id), db_path=db_path)


def add_assessment(
    student_id: str,
    course_id: int,
    assessment_title: str,
    obtained_marks: Any,
    total_marks: Any,
    *,
    assessment_type: str = "Quiz",
    assessment_date: Optional[str] = None,
    remarks: str = "",
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Validate and record an assessment score for a student's course."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    clean_title = _normalize_text(assessment_title, "assessment_title", required=True)
    clean_type = _normalize_text(assessment_type, "assessment_type") or "Quiz"
    if clean_type not in ALLOWED_ASSESSMENT_TYPES:
        allowed_str = ", ".join(ALLOWED_ASSESSMENT_TYPES)
        raise ValidationError(
            f"Invalid assessment_type '{clean_type}'. Allowed values: {allowed_str}."
        )
    clean_date = validate_assessment_date(assessment_date)
    clean_remarks = _normalize_text(remarks, "remarks")

    obtained, total = validate_assessment_marks(obtained_marks, total_marks)
    pct = calculate_percentage(obtained, total)

    course = models.fetch_course_by_id(int(course_id), db_path=db_path)
    if course is None:
        raise LookupError(f"Course with id {course_id} was not found.")
    if course["student_id"] != clean_student_id:
        raise ValidationError(
            f"Course {course_id} does not belong to student '{clean_student_id}'."
        )

    return models.insert_assessment(
        student_id=clean_student_id,
        course_id=int(course_id),
        assessment_title=clean_title,
        assessment_type=clean_type,
        obtained_marks=obtained,
        total_marks=total,
        percentage=pct,
        assessment_date=clean_date,
        remarks=clean_remarks,
        created_at=_utc_now_iso(),
        db_path=db_path,
    )


def get_student_assessments(
    student_id: str,
    course_id: Optional[int] = None,
    db_path: DbPathLike = None,
) -> list[dict[str, Any]]:
    """Retrieve assessments for a student, optionally filtered by course_id."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    cid = None if course_id is None else int(course_id)
    return models.fetch_assessments_by_student(
        clean_student_id,
        course_id=cid,
        db_path=db_path,
    )


def delete_assessment(
    assessment_id: int,
    db_path: DbPathLike = None,
) -> bool:
    """Delete an assessment record by primary key."""
    init_db(db_path)
    return models.delete_assessment_record(int(assessment_id), db_path=db_path)


def get_dashboard_data(
    student_id: str,
    db_path: DbPathLike = None,
    skill_gap_context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Load courses and assessments and return the full dashboard summary."""
    init_db(db_path)
    clean_student_id = validate_student_id(student_id)
    courses = models.fetch_courses_by_student(clean_student_id, db_path=db_path)
    assessments = models.fetch_assessments_by_student(clean_student_id, db_path=db_path)
    return build_dashboard_summary(
        courses=courses,
        assessments=assessments,
        student_id=clean_student_id,
        skill_gap_context=skill_gap_context,
    )


def list_students(db_path: DbPathLike = None) -> list[str]:
    """List distinct student IDs stored in the progress tracking database."""
    init_db(db_path)
    return models.fetch_distinct_students(db_path=db_path)
