"""Integration tests verifying all four SkillBridge modules in the root app.

Run all tests with:
    python -B -m unittest discover -s tests -v
"""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class TestMainAppIntegration(unittest.TestCase):
    """End-to-end checks for the integrated 4-module Flask application."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "skillbridge_integration.db"
        self.app = create_app(db_path=str(self.db_path))
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_all_four_blueprints_registered(self) -> None:
        expected = {
            "learner_profile",
            "skill_gap",
            "recommendations",
            "progress_reports",
        }
        self.assertTrue(expected.issubset(set(self.app.blueprints.keys())))

    def test_single_canonical_root_route(self) -> None:
        root_rules = [
            rule for rule in self.app.url_map.iter_rules() if rule.rule == "/"
        ]
        self.assertEqual(len(root_rules), 1)
        self.assertEqual(root_rules[0].endpoint, "learner_profile.index_page")

    def test_both_module_database_schemas_initialized(self) -> None:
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

        expected_tables = {
            "learners",
            "learner_skills",
            "completed_courses",
            "progress_courses",
            "progress_assessments",
            "progress_report_history",
        }
        self.assertTrue(expected_tables.issubset(tables))

    def test_all_main_pages_and_health_endpoints_respond(self) -> None:
        for route in (
            "/",
            "/skill-gap",
            "/recommendations",
            "/progress-reports",
            "/progress-reports/report",
        ):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200, f"{route} returned {response.status_code}")

        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json(), {"status": "ok", "module": "skillbridge"})

        api_health = self.client.get("/api/health")
        self.assertEqual(api_health.status_code, 200)
        self.assertTrue(api_health.get_json()["success"])

    def test_learner_profile_skill_gap_recommendations_and_progress_apis(self) -> None:
        # Module 1: Learner Profile API
        learners_resp = self.client.get("/api/learners")
        self.assertEqual(learners_resp.status_code, 200)
        self.assertTrue(learners_resp.get_json()["success"])

        # Module 2: Skill Gap API
        careers_resp = self.client.get("/api/skill-gap/careers")
        self.assertEqual(careers_resp.status_code, 200)
        self.assertIn("careers", careers_resp.get_json())

        # Module 3: Recommendations API (integrated with Skill Gap)
        rec_resp = self.client.post(
            "/api/recommendations/from-skill-gap",
            json={"target_role": "Data Analyst", "learner_skills": ["Python", "SQL"]},
        )
        self.assertEqual(rec_resp.status_code, 200)
        self.assertTrue(len(rec_resp.get_json()["recommendations"]) > 0)

        # Module 4: Progress Reports API + PDF export
        course_resp = self.client.post(
            "/api/progress-reports/courses",
            json={
                "student_id": "STU-INT-1",
                "course_name": "SQL & Databases",
                "completion_percentage": 60,
            },
        )
        self.assertEqual(course_resp.status_code, 201)

        pdf_resp = self.client.get("/api/progress-reports/report/pdf?student_id=STU-INT-1")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.headers["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.data.startswith(b"%PDF-"))

    def test_shared_navbar_renders_all_four_links_and_active_state(self) -> None:
        pages = (
            ("/", 'id="navLearnerProfileLink"', "Learner Profile"),
            ("/learners/1", 'id="navLearnerProfileLink"', "Learner Profile"),
            ("/skill-gap", 'id="navSkillGapLink"', "Skill Gap"),
            ("/recommendations", 'id="navRecommendationsLink"', "Recommendations"),
            ("/progress-reports", 'id="navProgressLink"', "Progress Reports"),
            ("/progress-reports/report", 'id="navProgressLink"', "Progress Reports"),
        )
        for route, active_id, active_label in pages:
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, f"{route} returned {resp.status_code}")
            html = resp.data.decode("utf-8")
            # Exactly one shared global navigation bar per page
            self.assertEqual(html.count('class="sb-global-nav no-print"'), 1, f"{route} navbar count")
            # Shared stylesheet loaded
            self.assertIn("css/navbar.css", html, f"{route} missing navbar.css")
            # All 4 required links present
            for link_text in ("Learner Profile", "Skill Gap", "Recommendations", "Progress Reports"):
                self.assertIn(link_text, html, f"{route} missing nav link {link_text}")
            # Active module highlighted with aria-current="page"
            self.assertIn('aria-current="page"', html, f"{route} missing aria-current")
            idx = html.index(active_id)
            snippet = html[idx : idx + 260]
            self.assertIn("is-active", snippet, f"{route} did not highlight {active_label}")
            self.assertIn('aria-current="page"', snippet, f"{route} missing aria-current on {active_label}")


if __name__ == "__main__":
    unittest.main()
