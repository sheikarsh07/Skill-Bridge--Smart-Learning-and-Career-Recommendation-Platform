"""Integration tests for Module 4 Flask Blueprint routes.

Run all tests with:
    python -B -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app_progress_reports import create_app


class TestProgressReportsRoutes(unittest.TestCase):
    """Integration tests covering HTML pages, JSON APIs, and CSV/PDF exports."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_routes.db"
        self.app = create_app(db_path=self.db_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _create_sample_course(
        self,
        student_id: str = "STU-100",
        course_name: str = "Python Basics",
        completion_percentage: float = 50.0,
        course_code: str = "PY101",
    ) -> dict:
        response = self.client.post(
            "/api/progress-reports/courses",
            json={
                "student_id": student_id,
                "course_name": course_name,
                "completion_percentage": completion_percentage,
                "course_code": course_code,
                "category": "Programming",
                "target_skill": "Python",
            },
        )
        self.assertEqual(response.status_code, 201)
        return response.get_json()

    # ------------------------------------------------------------------
    # Standalone app & HTML page routes
    # ------------------------------------------------------------------

    def test_root_redirects_to_dashboard(self) -> None:
        response = self.client.get("/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/progress-reports", response.headers["Location"])

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {"status": "ok", "module": "progress_reports"},
        )

    def test_dashboard_page_renders(self) -> None:
        self._create_sample_course()
        response = self.client.get("/progress-reports?student_id=STU-100")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"STU-100", response.data)

    def test_printable_report_page_renders_and_logs_html(self) -> None:
        self._create_sample_course()
        response = self.client.get("/progress-reports/report?student_id=STU-100")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"STU-100", response.data)

        history_resp = self.client.get(
            "/api/progress-reports/report/history?student_id=STU-100"
        )
        self.assertEqual(history_resp.status_code, 200)
        history = history_resp.get_json()["history"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["report_format"], "html")

    # ------------------------------------------------------------------
    # Course API routes
    # ------------------------------------------------------------------

    def test_create_list_get_update_delete_course_flow(self) -> None:
        created = self._create_sample_course(completion_percentage=0)
        course_id = created["id"]
        self.assertEqual(created["status"], "Pending")

        # List courses
        list_resp = self.client.get("/api/progress-reports/courses?student_id=STU-100")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.get_json()["courses"]), 1)

        # Get single course
        get_resp = self.client.get(f"/api/progress-reports/courses/{course_id}")
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.get_json()["course_name"], "Python Basics")

        # Update via PATCH -> Ongoing
        patch_resp = self.client.patch(
            f"/api/progress-reports/courses/{course_id}",
            json={"completion_percentage": 75, "notes": "Completed loops"},
        )
        self.assertEqual(patch_resp.status_code, 200)
        patched = patch_resp.get_json()
        self.assertEqual(patched["status"], "Ongoing")
        self.assertEqual(patched["notes"], "Completed loops")

        # Update via PUT -> Completed
        put_resp = self.client.put(
            f"/api/progress-reports/courses/{course_id}",
            json={"completion_percentage": 100, "student_id": "STU-100"},
        )
        self.assertEqual(put_resp.status_code, 200)
        self.assertEqual(put_resp.get_json()["status"], "Completed")

        # Delete
        del_resp = self.client.delete(
            f"/api/progress-reports/courses/{course_id}?student_id=STU-100"
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.get_json()["deleted"])

        # Missing after delete
        missing_resp = self.client.get(f"/api/progress-reports/courses/{course_id}")
        self.assertEqual(missing_resp.status_code, 404)

    def test_course_validation_and_error_responses(self) -> None:
        # Missing student_id query param
        self.assertEqual(self.client.get("/api/progress-reports/courses").status_code, 400)

        # Missing body
        self.assertEqual(self.client.post("/api/progress-reports/courses").status_code, 400)

        # Non-object JSON body
        resp_list = self.client.post("/api/progress-reports/courses", json=["invalid"])
        self.assertEqual(resp_list.status_code, 400)

        # Invalid percentage
        resp_pct = self.client.post(
            "/api/progress-reports/courses",
            json={
                "student_id": "STU-100",
                "course_name": "Bad Course",
                "completion_percentage": 150,
            },
        )
        self.assertEqual(resp_pct.status_code, 400)
        self.assertIn("error", resp_pct.get_json())

        # Duplicate course_code for same student
        course = self._create_sample_course(course_code="DUP1")
        dup_resp = self.client.post(
            "/api/progress-reports/courses",
            json={
                "student_id": "STU-100",
                "course_name": "Duplicate",
                "course_code": "DUP1",
            },
        )
        self.assertEqual(dup_resp.status_code, 400)

        # Update missing completion_percentage
        self.assertEqual(
            self.client.put(
                f"/api/progress-reports/courses/{course['id']}",
                json={"notes": "No percent"},
            ).status_code,
            400,
        )

        # Update missing course
        self.assertEqual(
            self.client.patch(
                "/api/progress-reports/courses/9999",
                json={"completion_percentage": 50},
            ).status_code,
            404,
        )

        # Ownership mismatch on update and delete
        self.assertEqual(
            self.client.patch(
                f"/api/progress-reports/courses/{course['id']}",
                json={"completion_percentage": 80, "student_id": "STU-999"},
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/progress-reports/courses/{course['id']}?student_id=STU-999"
            ).status_code,
            400,
        )

        # Delete missing course
        self.assertEqual(
            self.client.delete("/api/progress-reports/courses/9999").status_code,
            404,
        )

    def test_create_course_via_form_submission(self) -> None:
        resp = self.client.post(
            "/api/progress-reports/courses",
            data={
                "student_id": "STU-FORM",
                "course_name": "HTML & CSS",
                "completion_percentage": "40",
            },
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.get_json()
        self.assertEqual(data["status"], "Ongoing")
        self.assertEqual(data["student_id"], "STU-FORM")

    # ------------------------------------------------------------------
    # Assessment API routes
    # ------------------------------------------------------------------

    def test_assessment_create_list_delete_and_validation(self) -> None:
        course = self._create_sample_course(course_code="SQL101")
        cid = course["id"]

        # Create assessment
        create_resp = self.client.post(
            "/api/progress-reports/assessments",
            json={
                "student_id": "STU-100",
                "course_id": cid,
                "assessment_title": "SQL Joins Quiz",
                "assessment_type": "Quiz",
                "obtained_marks": 18,
                "total_marks": 20,
                "assessment_date": "2026-12-20",
            },
        )
        self.assertEqual(create_resp.status_code, 201)
        assessment = create_resp.get_json()
        self.assertEqual(assessment["percentage"], 90.0)

        # List assessments filtered by course_id
        list_resp = self.client.get(
            f"/api/progress-reports/assessments?student_id=STU-100&course_id={cid}"
        )
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.get_json()["assessments"]), 1)

        # Invalid course_id query param
        self.assertEqual(
            self.client.get(
                "/api/progress-reports/assessments?student_id=STU-100&course_id=abc"
            ).status_code,
            400,
        )

        # Obtained marks > total marks
        self.assertEqual(
            self.client.post(
                "/api/progress-reports/assessments",
                json={
                    "student_id": "STU-100",
                    "course_id": cid,
                    "assessment_title": "Over Max",
                    "obtained_marks": 25,
                    "total_marks": 20,
                },
            ).status_code,
            400,
        )

        # Non-existent course_id
        self.assertEqual(
            self.client.post(
                "/api/progress-reports/assessments",
                json={
                    "student_id": "STU-100",
                    "course_id": 9999,
                    "assessment_title": "Missing Course",
                    "obtained_marks": 10,
                    "total_marks": 20,
                },
            ).status_code,
            404,
        )

        # Cross-student course ownership mismatch
        self.assertEqual(
            self.client.post(
                "/api/progress-reports/assessments",
                json={
                    "student_id": "STU-OTHER",
                    "course_id": cid,
                    "assessment_title": "Unauthorized Course",
                    "obtained_marks": 10,
                    "total_marks": 20,
                },
            ).status_code,
            400,
        )

        # Delete assessment
        del_resp = self.client.delete(
            f"/api/progress-reports/assessments/{assessment['id']}"
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.get_json()["deleted"])

        # Missing assessment delete
        self.assertEqual(
            self.client.delete("/api/progress-reports/assessments/9999").status_code,
            404,
        )

    # ------------------------------------------------------------------
    # Dashboard, students & report export routes
    # ------------------------------------------------------------------

    def test_students_dashboard_and_report_exports(self) -> None:
        c1 = self._create_sample_course(
            student_id="STU-200",
            course_name="Python & Flask",
            completion_percentage=100,
            course_code="PF101",
        )
        self._create_sample_course(
            student_id="STU-200",
            course_name="Data Visualization",
            completion_percentage=25,
            course_code="DV101",
        )
        self.client.post(
            "/api/progress-reports/assessments",
            json={
                "student_id": "STU-200",
                "course_id": c1["id"],
                "assessment_title": "API Lab",
                "assessment_type": "Lab",
                "obtained_marks": 45,
                "total_marks": 50,
            },
        )

        # Students list
        students_resp = self.client.get("/api/progress-reports/students")
        self.assertEqual(students_resp.status_code, 200)
        self.assertIn("STU-200", students_resp.get_json()["students"])

        # Dashboard summary
        dash_resp = self.client.get("/api/progress-reports/dashboard?student_id=STU-200")
        self.assertEqual(dash_resp.status_code, 200)
        dash = dash_resp.get_json()
        self.assertEqual(dash["total_courses"], 2)
        self.assertEqual(dash["completed_courses"], 1)
        self.assertEqual(dash["ongoing_courses"], 1)
        self.assertEqual(dash["pending_courses"], 0)
        self.assertEqual(dash["overall_completion"], 62.5)
        self.assertEqual(dash["average_assessment_score"], 90.0)

        # Missing student_id on dashboard/report endpoints
        self.assertEqual(self.client.get("/api/progress-reports/dashboard").status_code, 400)
        self.assertEqual(self.client.get("/api/progress-reports/report").status_code, 400)
        self.assertEqual(self.client.get("/api/progress-reports/report/csv").status_code, 400)
        self.assertEqual(self.client.get("/api/progress-reports/report/pdf").status_code, 400)

        # JSON report
        json_report_resp = self.client.get("/api/progress-reports/report?student_id=STU-200")
        self.assertEqual(json_report_resp.status_code, 200)
        json_report = json_report_resp.get_json()
        self.assertEqual(json_report["student_id"], "STU-200")
        self.assertEqual(len(json_report["courses"]), 2)
        self.assertEqual(len(json_report["assessments"]), 1)

        # CSV download
        csv_resp = self.client.get("/api/progress-reports/report/csv?student_id=STU-200")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp.headers["Content-Type"])
        self.assertIn(
            'attachment; filename="progress_report_STU-200.csv"',
            csv_resp.headers["Content-Disposition"],
        )
        self.assertIn("Python & Flask", csv_resp.data.decode("utf-8"))

        # PDF download (also verifies XML escaping for '&' in course name)
        pdf_resp = self.client.get("/api/progress-reports/report/pdf?student_id=STU-200")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.headers["Content-Type"], "application/pdf")
        self.assertIn(
            'attachment; filename="progress_report_STU-200.pdf"',
            pdf_resp.headers["Content-Disposition"],
        )
        self.assertTrue(pdf_resp.data.startswith(b"%PDF-"))

        # History contains both CSV and PDF exports
        history_resp = self.client.get(
            "/api/progress-reports/report/history?student_id=STU-200"
        )
        self.assertEqual(history_resp.status_code, 200)
        formats = [item["report_format"] for item in history_resp.get_json()["history"]]
        self.assertEqual(formats, ["pdf", "csv"])


if __name__ == "__main__":
    unittest.main()
