
"""Unit and Flask integration tests for Module 3: Learning Recommendations.

Run with:
    python -B -m unittest tests.test_recommendations -v
"""

from __future__ import annotations

import unittest

from app_recommendations import create_app
from modules.recommendations import (
    get_available_interests,
    get_course_catalog,
    get_recommendations,
    recommend_courses,
    recommend_for_career,
)
from modules.skill_gap import CAREER_SKILLS


class TestRecommendations(unittest.TestCase):
    """Tests for the core recommendation engine."""

    def test_course_recommendation(self):
        skills = ["Python", "SQL"]
        interests = ["Data Science"]

        courses = [
            {
                "name": "Data Science",
                "skills": ["Python", "SQL"],
                "interests": ["Data Science"],
            },
            {
                "name": "Web Development",
                "skills": ["HTML", "CSS"],
                "interests": ["Web Development"],
            },
        ]

        result = recommend_courses(skills, interests, courses)

        self.assertEqual(result[0]["course"], "Data Science")
        self.assertEqual(result[0]["score"], 7)
        self.assertEqual(len(result), 1)


class TestRecommendationService(unittest.TestCase):
    """Tests for catalog coverage and Skill Gap integration."""

    def test_catalog_covers_all_skill_gap_career_skills(self):
        catalog = get_course_catalog()

        covered_skills = {
            skill.lower().strip()
            for course in catalog
            for skill in course["skills"]
        }

        missing = []

        for role, skills in CAREER_SKILLS.items():
            for skill in skills:
                if skill.lower().strip() not in covered_skills:
                    missing.append((role, skill))

        self.assertEqual(
            missing,
            [],
            f"Uncovered career skills: {missing}"
        )

    def test_get_recommendations_enriches_metadata_and_handles_strings(self):
        results = get_recommendations(
            skills="python, SQL, sql",
            interests="Data Science",
        )

        self.assertTrue(len(results) > 0)

        top = results[0]

        self.assertIn("course", top)
        self.assertIn("score", top)
        self.assertIn("reason", top)
        self.assertIn("matched_skills", top)
        self.assertIn("url", top)

        self.assertEqual(
            results,
            sorted(results, key=lambda r: r["score"], reverse=True)
        )

    def test_get_recommendations_invalid_type_raises(self):
        with self.assertRaises(TypeError):
            get_recommendations(skills=123, interests=[])

    def test_recommend_for_career_uses_skill_gap_missing_skills(self):
        bundle = recommend_for_career(
            learner_skills=["Python", "SQL"],
            target_role="Data Analyst",
        )

        self.assertEqual(
            bundle["skill_gap"]["target_role"],
            "Data Analyst"
        )

        self.assertIn(
            "Power BI",
            bundle["skill_gap"]["missing_skills"]
        )

        self.assertTrue(len(bundle["recommendations"]) > 0)

        self.assertEqual(
            len(bundle["learning_path"]),
            len(bundle["recommendations"])
        )

        self.assertEqual(bundle["learning_path"][0]["step"], 1)

    def test_recommend_for_career_all_skills_matched(self):
        all_skills = CAREER_SKILLS["Data Analyst"]

        bundle = recommend_for_career(
            learner_skills=all_skills,
            target_role="Data Analyst",
        )

        self.assertEqual(
            bundle["skill_gap"]["coverage_percentage"],
            100.0
        )

        self.assertEqual(bundle["recommendations"], [])
        self.assertEqual(bundle["learning_path"], [])

    def test_recommend_for_career_invalid_role_raises(self):
        with self.assertRaises(ValueError):
            recommend_for_career(["Python"], "Astronaut")

    def test_available_interests_non_empty(self):
        interests = get_available_interests()

        self.assertIn("Data Science", interests)
        self.assertIn("Web Development", interests)


class TestRecommendationRoutes(unittest.TestCase):
    """Integration tests for the recommendations Flask application."""

    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_root_redirects_and_health(self):
        root_resp = self.client.get("/", follow_redirects=False)

        self.assertEqual(root_resp.status_code, 302)
        self.assertIn(
            "/recommendations",
            root_resp.headers["Location"]
        )

        health_resp = self.client.get("/health")

        self.assertEqual(health_resp.status_code, 200)

        self.assertEqual(
            health_resp.get_json(),
            {"status": "ok", "module": "recommendations"},
        )

    def test_recommendations_page_and_static_assets(self):
        resp = self.client.get(
            "/recommendations?role=Web+Developer&skills=HTML,CSS"
        )

        self.assertEqual(resp.status_code, 200)

        html = resp.data.decode("utf-8")

        self.assertIn("Learning Recommendation System", html)
        self.assertIn("Web Developer", html)
        self.assertIn(
            "recommendations/css/recommendations.css",
            html
        )
        self.assertIn(
            "recommendations/js/recommendations.js",
            html
        )

        css = self.client.get(
            "/recommendations/static/recommendations/css/recommendations.css"
        )

        js = self.client.get(
            "/recommendations/static/recommendations/js/recommendations.js"
        )

        self.assertEqual(css.status_code, 200)
        self.assertEqual(js.status_code, 200)

        css.close()
        js.close()

    def test_courses_catalog_api(self):
        resp = self.client.get("/api/recommendations/courses")

        self.assertEqual(resp.status_code, 200)

        data = resp.get_json()

        self.assertTrue(len(data["courses"]) >= 10)
        self.assertEqual(len(data["careers"]), 5)
        self.assertIn("interests", data)

    def test_recommend_api_success_form_and_errors(self):
        resp = self.client.post(
            "/api/recommendations/recommend",
            json={
                "skills": ["Python", "SQL"],
                "interests": ["Data Science"]
            },
        )

        self.assertEqual(resp.status_code, 200)

        data = resp.get_json()

        self.assertTrue(len(data["recommendations"]) > 0)

        # Form submission support
        form_resp = self.client.post(
            "/api/recommendations/recommend",
            data={
                "skills": "HTML, CSS",
                "interests": "Web Development"
            },
        )

        self.assertEqual(form_resp.status_code, 200)

        self.assertTrue(
            len(form_resp.get_json()["recommendations"]) > 0
        )

        # Missing body
        self.assertEqual(
            self.client.post(
                "/api/recommendations/recommend"
            ).status_code,
            400,
        )

        # Non-object JSON
        self.assertEqual(
            self.client.post(
                "/api/recommendations/recommend",
                json=["bad"]
            ).status_code,
            400,
        )

        # Invalid field type
        self.assertEqual(
            self.client.post(
                "/api/recommendations/recommend",
                json={"skills": 123, "interests": []},
            ).status_code,
            400,
        )

    def test_from_skill_gap_api_success_and_errors(self):
        resp = self.client.post(
            "/api/recommendations/from-skill-gap",
            json={
                "target_role": "AI Engineer",
                "learner_skills": ["Python", "Git"],
                "interests": ["Artificial Intelligence"],
            },
        )

        self.assertEqual(resp.status_code, 200)

        data = resp.get_json()

        self.assertEqual(
            data["skill_gap"]["target_role"],
            "AI Engineer"
        )

        self.assertIn(
            "Machine Learning",
            data["skill_gap"]["missing_skills"]
        )

        self.assertTrue(len(data["recommendations"]) > 0)
        self.assertTrue(len(data["learning_path"]) > 0)

        # Invalid role
        bad_resp = self.client.post(
            "/api/recommendations/from-skill-gap",
            json={
                "target_role": "Unknown Role",
                "learner_skills": ["Python"]
            },
        )

        self.assertEqual(bad_resp.status_code, 400)
        self.assertIn("error", bad_resp.get_json())

        # Missing body
        self.assertEqual(
            self.client.post(
                "/api/recommendations/from-skill-gap"
            ).status_code,
            400,
        )


if __name__ == "__main__":
    unittest.main()
