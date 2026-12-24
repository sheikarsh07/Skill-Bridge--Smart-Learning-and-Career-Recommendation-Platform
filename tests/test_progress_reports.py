"""Unit tests for Module 4: Progress Tracking and Report Generation (backend).

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path

from modules.progress_reports import (
    ValidationError,
    add_assessment,
    add_course,
    build_dashboard_summary,
    build_student_report_data,
    calculate_average_assessment_score,
    calculate_overall_progress,
    calculate_percentage,
    delete_course,
    determine_course_status,
    generate_csv_report,
    generate_pdf_report,
    get_dashboard_data,
    get_report_history,
    get_student_assessments,
    get_student_courses,
    init_db,
    list_students,
    record_report_generation,
    update_course_progress,
)


class _TempDBTestCase(unittest.TestCase):
    """Base test case supplying an isolated temporary SQLite database."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_progress.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()


class TestDatabaseSchema(_TempDBTestCase):
    """Tests for module-local SQLite schema, indexes, and FK constraints."""

    def test_required_tables_are_created(self) -> None:
        conn = sqlite3.connect(str(self.db_path))
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        finally:
            conn.close()

        self.assertIn("progress_courses", tables)
        self.assertIn("progress_assessments", tables)
        self.assertIn("progress_report_history", tables)

    def test_duplicate_course_code_per_student_rejected(self) -> None:
        add_course("STU-001", "Python Basics", course_code="PY101", db_path=self.db_path)
        # Same code for a different student is allowed.
        other = add_course(
            "STU-002", "Python Basics", course_code="PY101", db_path=self.db_path
        )
        self.assertEqual(other["student_id"], "STU-002")

        with self.assertRaises(ValidationError):
            add_course(
                "STU-001",
                "Python Duplicate",
                course_code="PY101",
                db_path=self.db_path,
            )

    def test_deleting_course_cascades_to_assessments(self) -> None:
        course = add_course("STU-001", "SQL Mastery", 50, db_path=self.db_path)
        add_assessment(
            "STU-001",
            course["id"],
            "Joins Quiz",
            18,
            20,
            db_path=self.db_path,
        )
        self.assertEqual(len(get_student_assessments("STU-001", db_path=self.db_path)), 1)

        removed = delete_course(course["id"], student_id="STU-001", db_path=self.db_path)
        self.assertTrue(removed)
        self.assertEqual(get_student_courses("STU-001", db_path=self.db_path), [])
        self.assertEqual(get_student_assessments("STU-001", db_path=self.db_path), [])

    def test_list_students_returns_distinct_sorted_ids(self) -> None:
        add_course("STU-020", "Flask", db_path=self.db_path)
        add_course("STU-005", "Data Viz", db_path=self.db_path)
        add_course("STU-020", "SQL", db_path=self.db_path)
        self.assertEqual(list_students(db_path=self.db_path), ["STU-005", "STU-020"])


class TestProgressCalculationsAndValidation(_TempDBTestCase):
    """Tests for course status rules, overall completion, and validation."""

    def test_determine_course_status_boundaries(self) -> None:
        self.assertEqual(determine_course_status(0), "Pending")
        self.assertEqual(determine_course_status(0.0), "Pending")
        self.assertEqual(determine_course_status(0.1), "Ongoing")
        self.assertEqual(determine_course_status(50), "Ongoing")
        self.assertEqual(determine_course_status(99.99), "Ongoing")
        self.assertEqual(determine_course_status(100), "Completed")

    def test_invalid_completion_percentage_raises_validation_error(self) -> None:
        for bad_value in (-1, 100.1, "abc", True, float("nan"), float("inf"), None):
            with self.assertRaises(ValidationError):
                determine_course_status(bad_value)  # type: ignore[arg-type]

    def test_calculate_overall_progress(self) -> None:
        self.assertEqual(calculate_overall_progress([]), 0.0)
        courses = [
            {"completion_percentage": 100.0},
            {"completion_percentage": 50.0},
            {"completion_percentage": 0.0},
        ]
        self.assertEqual(calculate_overall_progress(courses), 50.0)

    def test_add_and_update_course_auto_updates_status(self) -> None:
        course = add_course(
            "STU-100",
            "  Python   for   Data  ",
            0,
            course_code="DS-101",
            target_skill="Python",
            db_path=self.db_path,
        )
        self.assertEqual(course["course_name"], "Python for Data")
        self.assertEqual(course["status"], "Pending")

        updated = update_course_progress(
            course["id"], 62.5, notes="Finished Pandas unit", db_path=self.db_path
        )
        self.assertEqual(updated["completion_percentage"], 62.5)
        self.assertEqual(updated["status"], "Ongoing")
        self.assertEqual(updated["notes"], "Finished Pandas unit")

        completed = update_course_progress(course["id"], 100, db_path=self.db_path)
        self.assertEqual(completed["status"], "Completed")

    def test_update_missing_course_raises_lookup_error(self) -> None:
        with self.assertRaises(LookupError):
            update_course_progress(9999, 50, db_path=self.db_path)

    def test_empty_student_or_course_name_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            add_course("   ", "Valid Course", db_path=self.db_path)
        with self.assertRaises(ValidationError):
            add_course("STU-100", "   ", db_path=self.db_path)

    def test_student_ownership_checked_on_update_and_delete(self) -> None:
        course = add_course("STU-A", "Git", 20, db_path=self.db_path)
        with self.assertRaises(ValidationError):
            update_course_progress(
                course["id"], 80, student_id="STU-B", db_path=self.db_path
            )
        with self.assertRaises(ValidationError):
            delete_course(course["id"], student_id="STU-B", db_path=self.db_path)


class TestAssessmentsAndValidation(_TempDBTestCase):
    """Tests for marks validation, percentage math, and averages."""

    def test_calculate_percentage(self) -> None:
        self.assertEqual(calculate_percentage(18, 20), 90.0)
        self.assertEqual(calculate_percentage(0, 50), 0.0)
        self.assertEqual(calculate_percentage(2, 3), 66.67)

    def test_invalid_marks_raise_validation_error(self) -> None:
        cases = [
            (-5, 20),
            (21, 20),
            (10, 0),
            (10, -10),
            ("ten", 20),
            (True, 20),
            (float("nan"), 20),
            (10, float("inf")),
        ]
        for obtained, total in cases:
            with self.assertRaises(ValidationError):
                calculate_percentage(obtained, total)

    def test_average_assessment_score(self) -> None:
        self.assertEqual(calculate_average_assessment_score([]), 0.0)
        assessments = [
            {"percentage": 80.0},
            {"percentage": 90.0},
            {"percentage": 100.0},
        ]
        self.assertEqual(calculate_average_assessment_score(assessments), 90.0)

    def test_add_assessment_persists_percentage_and_checks_ownership(self) -> None:
        c1 = add_course("STU-101", "Statistics", 40, db_path=self.db_path)
        c2 = add_course("STU-102", "Excel", 10, db_path=self.db_path)

        a1 = add_assessment(
            "STU-101",
            c1["id"],
            "Probability Quiz",
            17,
            20,
            assessment_type="Quiz",
            assessment_date="2026-12-20",
            db_path=self.db_path,
        )
        self.assertEqual(a1["percentage"], 85.0)
        self.assertEqual(a1["course_name"], "Statistics")

        with self.assertRaises(ValidationError):
            add_assessment(
                "STU-101",
                c2["id"],
                "Wrong Student Course",
                5,
                10,
                db_path=self.db_path,
            )

        with self.assertRaises(LookupError):
            add_assessment(
                "STU-101",
                9999,
                "Missing Course",
                5,
                10,
                db_path=self.db_path,
            )

        with self.assertRaises(ValidationError):
            add_assessment(
                "STU-101",
                c1["id"],
                "Bad Type",
                5,
                10,
                assessment_type="OralTest",
                db_path=self.db_path,
            )

        with self.assertRaises(ValidationError):
            add_assessment(
                "STU-101",
                c1["id"],
                "Bad Date",
                5,
                10,
                assessment_date="20-12-2026",
                db_path=self.db_path,
            )


class TestDashboardAndReports(_TempDBTestCase):
    """Tests for dashboard aggregation, CSV export, PDF export, and history."""

    def _seed_student(self, student_id: str = "STU-200") -> None:
        python_course = add_course(
            student_id,
            "Python Programming",
            100,
            course_code="CS101",
            category="Core",
            target_skill="Python",
            db_path=self.db_path,
        )
        sql_course = add_course(
            student_id,
            "SQL Databases",
            50,
            course_code="DB101",
            category="Data",
            target_skill="SQL",
            db_path=self.db_path,
        )
        add_course(
            student_id,
            "Power BI Dashboards",
            0,
            course_code="BI101",
            category="Analytics",
            target_skill="Power BI",
            db_path=self.db_path,
        )
        add_assessment(
            student_id,
            python_course["id"],
            "Final Exam",
            90,
            100,
            assessment_type="Exam",
            assessment_date="2026-12-10",
            db_path=self.db_path,
        )
        add_assessment(
            student_id,
            sql_course["id"],
            "Queries Quiz",
            16,
            20,
            assessment_type="Quiz",
            assessment_date="2026-12-18",
            db_path=self.db_path,
        )

    def test_dashboard_summary_metrics(self) -> None:
        self._seed_student("STU-200")
        skill_gap_ctx = {
            "target_role": "Data Analyst",
            "matched_skills": ["Python", "SQL"],
            "missing_skills": ["Power BI"],
            "coverage_percentage": 25.0,
        }
        dashboard = get_dashboard_data(
            "STU-200",
            db_path=self.db_path,
            skill_gap_context=skill_gap_ctx,
        )

        self.assertEqual(dashboard["student_id"], "STU-200")
        self.assertEqual(dashboard["total_courses"], 3)
        self.assertEqual(dashboard["completed_courses"], 1)
        self.assertEqual(dashboard["ongoing_courses"], 1)
        self.assertEqual(dashboard["pending_courses"], 1)
        self.assertEqual(dashboard["overall_completion"], 50.0)
        self.assertEqual(dashboard["total_assessments"], 2)
        self.assertEqual(dashboard["average_assessment_score"], 85.0)
        self.assertEqual(dashboard["skill_gap_context"]["target_role"], "Data Analyst")

        by_name = {c["course_name"]: c for c in dashboard["course_progress"]}
        self.assertEqual(by_name["Python Programming"]["average_score"], 90.0)
        self.assertEqual(by_name["SQL Databases"]["average_score"], 80.0)
        self.assertEqual(by_name["Power BI Dashboards"]["assessment_count"], 0)

    def test_build_dashboard_summary_for_empty_student(self) -> None:
        summary = build_dashboard_summary([], [], "STU-EMPTY")
        self.assertEqual(summary["total_courses"], 0)
        self.assertEqual(summary["overall_completion"], 0.0)
        self.assertEqual(summary["average_assessment_score"], 0.0)

    def test_csv_report_generation(self) -> None:
        self._seed_student("STU-200")
        report_data = build_student_report_data("STU-200", db_path=self.db_path)
        csv_bytes = generate_csv_report(report_data)

        text = csv_bytes.decode("utf-8")
        rows = list(csv.reader(io.StringIO(text)))
        flat_text = "\n".join(",".join(row) for row in rows)

        self.assertIn("Skill Bridge - Student Progress Report", flat_text)
        self.assertIn("STU-200", flat_text)
        self.assertIn("Python Programming", flat_text)
        self.assertIn("Queries Quiz", flat_text)
        self.assertIn("85.00", flat_text)

    def test_pdf_report_generation(self) -> None:
        self._seed_student("STU-200")
        report_data = build_student_report_data(
            "STU-200",
            db_path=self.db_path,
            skill_gap_context={
                "target_role": "Data Analyst",
                "matched_skills": ["Python"],
                "missing_skills": ["Power BI"],
                "coverage_percentage": 12.5,
            },
        )
        pdf_bytes = generate_pdf_report(report_data)

        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_report_history_logging(self) -> None:
        self._seed_student("STU-200")
        report_data = build_student_report_data("STU-200", db_path=self.db_path)

        record_report_generation("STU-200", "pdf", report_data, db_path=self.db_path)
        record_report_generation("STU-200", "csv", report_data, db_path=self.db_path)
        history = get_report_history("STU-200", db_path=self.db_path)

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["report_format"], "csv")
        self.assertEqual(history[1]["report_format"], "pdf")
        self.assertEqual(history[0]["total_courses"], 3)

        with self.assertRaises(ValidationError):
            record_report_generation("STU-200", "xlsx", report_data, db_path=self.db_path)


if __name__ == "__main__":
    unittest.main()
