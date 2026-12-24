"""Module 2: Skill Gap Analysis package.

Public exports for easy integration by other team modules:
    - analyze_skill_gap(learner_skills, target_role)
    - clean_learner_skills(learner_skills)
    - CAREER_SKILLS
    - get_all_careers()
    - get_required_skills(target_role)
    - get_career_catalog()
    - skill_gap_bp (Flask Blueprint)
"""

from .analysis import analyze_skill_gap, clean_learner_skills, normalize_skill
from .career_data import (
    CAREER_SKILLS,
    get_all_careers,
    get_career_catalog,
    get_required_skills,
    resolve_career_name,
)

# Import the Flask Blueprint lazily so pure Python unit tests and other
# non-Flask scripts can still import analyze_skill_gap without errors.
try:
    from .routes import skill_gap_bp
except ImportError:
    skill_gap_bp = None

__all__ = [
    "CAREER_SKILLS",
    "analyze_skill_gap",
    "clean_learner_skills",
    "get_all_careers",
    "get_career_catalog",
    "get_required_skills",
    "normalize_skill",
    "resolve_career_name",
    "skill_gap_bp",
]
