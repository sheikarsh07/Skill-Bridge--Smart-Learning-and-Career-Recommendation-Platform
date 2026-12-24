
import unittest
from modules.recommendations.engine import recommend_courses


class TestRecommendations(unittest.TestCase):

    def test_course_recommendation(self):
        skills = ["Python", "SQL"]
        interests = ["Data Science"]

        courses = [
            {
                "name": "Data Science",
                "skills": ["Python", "SQL"],
                "interests": ["Data Science"]
            },
            {
                "name": "Web Development",
                "skills": ["HTML", "CSS"],
                "interests": ["Web Development"]
            }
        ]

        result = recommend_courses(skills, interests, courses)

        self.assertEqual(result[0]["course"], "Data Science")
        self.assertEqual(len(result), 1)


if __name__ == "__main__":
    unittest.main()
