"""Module 3: Learning Recommendation System package.

Public exports for integration by other Skill Bridge modules:
    - recommend_courses(skills, interests, courses)  (preserved original engine)
    - COURSE_CATALOG
    - get_course_catalog()
    - get_available_interests()
    - get_recommendations(skills, interests=None, courses=None)
    - recommend_for_career(learner_skills, target_role, interests=None, courses=None)
    - recommendations_bp (Flask Blueprint)
"""

from __future__ import annotations

from modules.recommendations.catalog import (
    COURSE_CATALOG,
    get_available_interests,
    get_course_catalog,
)
from modules.recommendations.engine import recommend_courses
from modules.recommendations.service import (
    get_recommendations,
    normalize_string_list,
    recommend_for_career,
)

# Import Blueprint lazily so pure Python callers/tests can import engine functions
# without requiring Flask context.
try:
    from modules.recommendations.routes import recommendations_bp
except ImportError:
    recommendations_bp = None

__all__ = [
    "COURSE_CATALOG",
    "get_available_interests",
    "get_course_catalog",
    "get_recommendations",
    "normalize_string_list",
    "recommend_courses",
    "recommend_for_career",
    "recommendations_bp",
]
