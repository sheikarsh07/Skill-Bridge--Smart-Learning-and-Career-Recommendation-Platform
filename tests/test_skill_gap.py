"""Unit tests for Module 2: Skill Gap Analysis.

Run all tests with:
    python -m unittest discover -s tests -v
"""

import unittest

from app import create_app
from modules.skill_gap.analysis import analyze_skill_gap, clean_learner_skills
from modules.skill_gap.career_data import CAREER_SKILLS, get_all_careers, get_required_skills


class TestSkillGapAnalysis(unittest.TestCase):
    """Tests for core skill comparison and coverage calculation logic."""

    def test_required_careers_exist(self):
        """All five required career roles should be present in the database."""
        careers = get_all_careers()
        expected = [
            "Data Analyst",
            "AI Engineer",
            "Web Developer",
            "Python Developer",
            "Data Scientist",
        ]
        for role in expected:
            self.assertIn(role, careers)

    def test_return_dictionary_structure(self):
        """Returned dictionary must contain all expected keys."""
        result = analyze_skill_gap(["Python", "SQL"], "Data Analyst")
        expected_keys = {
            "target_role",
            "existing_skills",
            "required_skills",
            "matched_skills",
            "missing_skills",
            "additional_skills",
            "coverage_percentage",
        }
        self.assertEqual(set(result.keys()), expected_keys)

    def test_correct_skill_matching_and_missing_detection(self):
        """Matched, missing, and coverage values should be calculated accurately."""
        required = get_required_skills("Data Analyst")
        learner_skills = ["Python", "SQL", "Statistics", "Power BI"]
        result = analyze_skill_gap(learner_skills, "Data Analyst")

        self.assertEqual(result["target_role"], "Data Analyst")
        self.assertEqual(
            result["matched_skills"],
            ["Python", "SQL", "Statistics", "Power BI"],
        )
        expected_missing = [skill for skill in required if skill not in learner_skills]
        self.assertEqual(result["missing_skills"], expected_missing)
        self.assertEqual(result["additional_skills"], [])
        self.assertEqual(result["coverage_percentage"], 50.0)

    def test_duplicate_skill_handling(self):
        """Duplicate skills must be removed and counted only once."""
        result = analyze_skill_gap(
            ["Python", "Python", "SQL", "sql", "Docker", "DOCKER"],
            "Data Analyst",
        )
        self.assertEqual(result["matched_skills"], ["Python", "SQL"])
        self.assertEqual(result["additional_skills"], ["Docker"])
        self.assertEqual(result["existing_skills"], ["Python", "SQL", "Docker"])
        self.assertEqual(result["coverage_percentage"], 25.0)

    def test_case_insensitive_and_whitespace_matching(self):
        """Python, python, PYTHON, and padded spaces should all match identically."""
        result = analyze_skill_gap(
            ["  python  ", "SQL", "  power   bi "],
            "data analyst",
        )
        self.assertEqual(result["target_role"], "Data Analyst")
        self.assertEqual(result["matched_skills"], ["Python", "SQL", "Power BI"])
        self.assertEqual(result["coverage_percentage"], 37.5)

    def test_empty_skill_input(self):
        """Empty list, empty string, and None should cleanly return 0% coverage."""
        for empty_input in ([], "", "   , , ", None):
            result = analyze_skill_gap(empty_input, "Web Developer")
            self.assertEqual(result["existing_skills"], [])
            self.assertEqual(result["matched_skills"], [])
            self.assertEqual(result["additional_skills"], [])
            self.assertEqual(
                result["missing_skills"],
                CAREER_SKILLS["Web Developer"],
            )
            self.assertEqual(result["coverage_percentage"], 0.0)

    def test_invalid_skill_entries_are_ignored(self):
        """Symbols-only, digit-only, and non-string items should be ignored safely."""
        cleaned = clean_learner_skills(["Python", "---", "12345", "!@#", None, 42, "C++"])
        labels = [label for _, label in cleaned]
        self.assertEqual(labels, ["Python", "C++"])

    def test_invalid_career_selection_raises_value_error(self):
        """Unknown or blank career roles should raise a clear ValueError."""
        for invalid_role in ("Astronaut", "", "   ", None):
            with self.assertRaises(ValueError):
                analyze_skill_gap(["Python"], invalid_role)

    def test_hundred_percent_coverage(self):
        """Having every required skill should return 100.0% coverage and no missing skills."""
        all_required = list(CAREER_SKILLS["Python Developer"])
        result = analyze_skill_gap(all_required, "Python Developer")

        self.assertEqual(result["coverage_percentage"], 100.0)
        self.assertEqual(result["matched_skills"], all_required)
        self.assertEqual(result["missing_skills"], [])
        self.assertEqual(result["additional_skills"], [])

    def test_zero_percent_coverage(self):
        """Having only unrelated skills should return 0.0% coverage and list them as additional."""
        result = analyze_skill_gap(["Photoshop", "Video Editing"], "AI Engineer")

        self.assertEqual(result["coverage_percentage"], 0.0)
        self.assertEqual(result["matched_skills"], [])
        self.assertEqual(result["missing_skills"], CAREER_SKILLS["AI Engineer"])
        self.assertEqual(result["additional_skills"], ["Photoshop", "Video Editing"])

    def test_additional_skills_detection(self):
        """Skills outside the selected career requirements appear under additional_skills."""
        result = analyze_skill_gap(
            ["HTML", "CSS", "Docker", "Kubernetes"],
            "Web Developer",
        )
        self.assertEqual(result["matched_skills"], ["HTML", "CSS"])
        self.assertEqual(result["additional_skills"], ["Docker", "Kubernetes"])
        self.assertEqual(result["coverage_percentage"], 25.0)

    def test_comma_separated_string_input(self):
        """Comma-separated learner skill strings should work just like lists."""
        result = analyze_skill_gap("Python, sql, pandas, Tableau", "Data Scientist")
        self.assertEqual(result["matched_skills"], ["Python", "SQL", "Pandas"])
        self.assertEqual(result["additional_skills"], ["Tableau"])
        self.assertEqual(result["coverage_percentage"], 37.5)

    def test_invalid_learner_skills_type_raises_type_error(self):
        """Passing unsupported types like int or dict should raise TypeError."""
        for invalid_input in (123, {"Python": True}):
            with self.assertRaises(TypeError):
                analyze_skill_gap(invalid_input, "Data Analyst")


class TestSkillGapRoutes(unittest.TestCase):
    """Integration tests for the Flask Blueprint routes."""

    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_dashboard_route_renders(self):
        """GET /skill-gap should return HTTP 200 and contain the dashboard heading."""
        response = self.client.get("/skill-gap")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Skill Gap Analysis", response.data)
        self.assertIn(b"Data Analyst", response.data)

    def test_root_redirects_to_dashboard(self):
        """Integrated GET / should serve the canonical Learner Profile landing page."""
        response = self.client.get("/", follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Learner Profiles", response.data)

    def test_careers_api(self):
        """GET /api/skill-gap/careers should return all predefined careers."""
        response = self.client.get("/api/skill-gap/careers")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("careers", data)
        names = [career["name"] for career in data["careers"]]
        self.assertIn("Data Analyst", names)
        self.assertIn("AI Engineer", names)

    def test_analyze_api_success(self):
        """POST /api/skill-gap/analyze should return valid JSON analysis results."""
        response = self.client.post(
            "/api/skill-gap/analyze",
            json={
                "target_role": "Data Analyst",
                "learner_skills": ["python", "SQL", "Docker"],
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["target_role"], "Data Analyst")
        self.assertEqual(data["matched_skills"], ["Python", "SQL"])
        self.assertEqual(data["additional_skills"], ["Docker"])
        self.assertEqual(data["coverage_percentage"], 25.0)

    def test_analyze_api_invalid_career_returns_400(self):
        """Invalid target role should return HTTP 400 with an error message."""
        response = self.client.post(
            "/api/skill-gap/analyze",
            json={"target_role": "Unknown Role", "learner_skills": ["Python"]},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_analyze_api_missing_body_returns_400(self):
        """Sending an empty body should return HTTP 400."""
        response = self.client.post("/api/skill-gap/analyze")
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_analyze_api_non_object_json_returns_400(self):
        """Sending a JSON array instead of an object should return HTTP 400."""
        response = self.client.post("/api/skill-gap/analyze", json=["Python", "SQL"])
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_analyze_api_form_submission(self):
        """POST /api/skill-gap/analyze should also support form-encoded data."""
        response = self.client.post(
            "/api/skill-gap/analyze",
            data={"target_role": "Web Developer", "learner_skills": "HTML, CSS"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["target_role"], "Web Developer")
        self.assertEqual(data["matched_skills"], ["HTML", "CSS"])
        self.assertEqual(data["coverage_percentage"], 25.0)

    def test_dashboard_query_params_and_category(self):
        """GET /skill-gap?role=...&skills=... should render the matching role and category."""
        response = self.client.get("/skill-gap?role=Web+Developer&skills=HTML,CSS")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="summaryRole">Web Developer<', response.data)
        self.assertIn(b'id="summaryCategory">Web Engineering<', response.data)

    def test_dashboard_invalid_query_role_falls_back(self):
        """Invalid role query param should fall back cleanly to the default sample profile."""
        response = self.client.get("/skill-gap?role=Astronaut")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="summaryRole">Data Analyst<', response.data)
        self.assertIn(b'id="summaryCategory">Analytics<', response.data)

    def test_health_endpoint(self):
        """GET /health should return OK status for the integrated SkillBridge app."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok", "module": "skillbridge"})


if __name__ == "__main__":
    unittest.main()
