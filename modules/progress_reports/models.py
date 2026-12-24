"""SQLite data-access layer (repository functions) for Progress Tracking."""

from __future__ import annotations

import sqlite3
from typing import Any, Optional

from modules.progress_reports.database import DbPathLike, db_session


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
    if row is None:
        return None
    return dict(row)


# ---------------------------------------------------------------------------
# Course records
# ---------------------------------------------------------------------------


def insert_course(
    *,
    student_id: str,
    course_name: str,
    completion_percentage: float,
    status: str,
    created_at: str,
    updated_at: str,
    course_code: Optional[str] = None,
    category: str = "General",
    target_skill: Optional[str] = None,
    notes: str = "",
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Insert a new course progress record and return the stored row."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO progress_courses (
                student_id,
                course_code,
                course_name,
                category,
                target_skill,
                completion_percentage,
                status,
                notes,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                course_code,
                course_name,
                category,
                target_skill,
                completion_percentage,
                status,
                notes,
                created_at,
                updated_at,
            ),
        )
        row = conn.execute(
            "SELECT * FROM progress_courses WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def fetch_course_by_id(
    course_id: int,
    db_path: DbPathLike = None,
) -> Optional[dict[str, Any]]:
    """Fetch a single course record by primary key."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM progress_courses WHERE id = ?",
            (course_id,),
        ).fetchone()
    return _row_to_dict(row)


def fetch_courses_by_student(
    student_id: str,
    db_path: DbPathLike = None,
) -> list[dict[str, Any]]:
    """Fetch all course records for a given student ordered newest-updated first."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM progress_courses
            WHERE student_id = ?
            ORDER BY id ASC
            """,
            (student_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def update_course_record(
    *,
    course_id: int,
    completion_percentage: float,
    status: str,
    updated_at: str,
    notes: Optional[str] = None,
    db_path: DbPathLike = None,
) -> Optional[dict[str, Any]]:
    """Update a course's completion percentage, status, and optional notes."""
    with db_session(db_path) as conn:
        if notes is None:
            conn.execute(
                """
                UPDATE progress_courses
                SET completion_percentage = ?, status = ?, updated_at = ?
                WHERE id = ?
                """,
                (completion_percentage, status, updated_at, course_id),
            )
        else:
            conn.execute(
                """
                UPDATE progress_courses
                SET completion_percentage = ?, status = ?, notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (completion_percentage, status, notes, updated_at, course_id),
            )
        row = conn.execute(
            "SELECT * FROM progress_courses WHERE id = ?",
            (course_id,),
        ).fetchone()
    return _row_to_dict(row)


def delete_course_record(
    course_id: int,
    db_path: DbPathLike = None,
) -> bool:
    """Delete a course (and cascade-delete its assessments). Returns True if removed."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM progress_courses WHERE id = ?",
            (course_id,),
        )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Assessment records
# ---------------------------------------------------------------------------


def insert_assessment(
    *,
    student_id: str,
    course_id: int,
    assessment_title: str,
    obtained_marks: float,
    total_marks: float,
    percentage: float,
    assessment_date: str,
    created_at: str,
    assessment_type: str = "Quiz",
    remarks: str = "",
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Insert a new assessment record and return the stored row."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO progress_assessments (
                student_id,
                course_id,
                assessment_title,
                assessment_type,
                obtained_marks,
                total_marks,
                percentage,
                assessment_date,
                remarks,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                course_id,
                assessment_title,
                assessment_type,
                obtained_marks,
                total_marks,
                percentage,
                assessment_date,
                remarks,
                created_at,
            ),
        )
        row = conn.execute(
            """
            SELECT a.*, c.course_name, c.course_code
            FROM progress_assessments a
            JOIN progress_courses c ON c.id = a.course_id
            WHERE a.id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def fetch_assessments_by_student(
    student_id: str,
    course_id: Optional[int] = None,
    db_path: DbPathLike = None,
) -> list[dict[str, Any]]:
    """Fetch assessment records for a student, optionally filtered by course."""
    with db_session(db_path) as conn:
        if course_id is not None:
            rows = conn.execute(
                """
                SELECT a.*, c.course_name, c.course_code
                FROM progress_assessments a
                JOIN progress_courses c ON c.id = a.course_id
                WHERE a.student_id = ? AND a.course_id = ?
                ORDER BY a.assessment_date DESC, a.id DESC
                """,
                (student_id, course_id),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT a.*, c.course_name, c.course_code
                FROM progress_assessments a
                JOIN progress_courses c ON c.id = a.course_id
                WHERE a.student_id = ?
                ORDER BY a.assessment_date DESC, a.id DESC
                """,
                (student_id,),
            ).fetchall()
    return [dict(row) for row in rows]


def delete_assessment_record(
    assessment_id: int,
    db_path: DbPathLike = None,
) -> bool:
    """Delete a single assessment record. Returns True if removed."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM progress_assessments WHERE id = ?",
            (assessment_id,),
        )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Report history & student directory
# ---------------------------------------------------------------------------


def insert_report_history(
    *,
    student_id: str,
    report_format: str,
    generated_at: str,
    overall_completion: float,
    average_score: float,
    total_courses: int,
    total_assessments: int,
    db_path: DbPathLike = None,
) -> dict[str, Any]:
    """Store metadata describing a generated report."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO progress_report_history (
                student_id,
                report_format,
                generated_at,
                overall_completion,
                average_score,
                total_courses,
                total_assessments
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                report_format,
                generated_at,
                overall_completion,
                average_score,
                total_courses,
                total_assessments,
            ),
        )
        row = conn.execute(
            "SELECT * FROM progress_report_history WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def fetch_report_history(
    student_id: str,
    db_path: DbPathLike = None,
) -> list[dict[str, Any]]:
    """Fetch previously generated report log entries for a student."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM progress_report_history
            WHERE student_id = ?
            ORDER BY id DESC
            """,
            (student_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_distinct_students(db_path: DbPathLike = None) -> list[str]:
    """Return sorted distinct student IDs present in the module database."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT student_id FROM progress_courses
            UNION
            SELECT DISTINCT student_id FROM progress_report_history
            ORDER BY student_id ASC
            """
        ).fetchall()
    return [row["student_id"] for row in rows]
