"""Recommendation service layer wrapping the preserved engine & Skill Gap module."""

from __future__ import annotations

from typing import Any, Optional

from modules.recommendations.catalog import COURSE_CATALOG, get_course_catalog
from modules.recommendations.engine import recommend_courses
from modules.skill_gap import analyze_skill_gap, get_career_catalog


def normalize_string_list(value: Any, field_name: str) -> list[str]:
    """Normalize a list/tuple/set or comma-separated string into unique strings.

    Raises:
        TypeError: If ``value`` is not None, string, or sequence/set of strings.
    """
    if value is None:
        return []

    if isinstance(value, str):
        raw_items = value.split(",")
    elif isinstance(value, (list, tuple, set)):
        raw_items = list(value)
    else:
        raise TypeError(
            f"{field_name} must be a list, tuple, set, or comma-separated string."
        )

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, str):
            continue
        display = " ".join(item.strip().split())
        if not display:
            continue
        key = display.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(display)
    return cleaned


def _enrich_recommendations(
    raw_results: list[dict[str, Any]],
    skills: list[str],
    interests: list[str],
    catalog: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_name = {course["name"]: course for course in catalog}
    user_skills_lower = {s.lower().strip() for s in skills}
    user_interests_lower = {i.lower().strip() for i in interests}

    enriched: list[dict[str, Any]] = []
    for item in raw_results:
        course = by_name.get(item["course"], {})
        matched_skills = [
            s for s in course.get("skills", []) if s.lower().strip() in user_skills_lower
        ]
        matched_interests = [
            i
            for i in course.get("interests", [])
            if i.lower().strip() in user_interests_lower
        ]

        if matched_skills and matched_interests:
            reason = (
                f"Covers {', '.join(matched_skills)} and aligns with "
                f"{', '.join(matched_interests)}"
            )
        elif matched_skills:
            reason = f"Matches target skills: {', '.join(matched_skills)}"
        elif matched_interests:
            reason = f"Aligns with your interests: {', '.join(matched_interests)}"
        else:
            reason = item.get("reason", "Matched with your skills and interests")

        enriched.append(
            {
                "course": item["course"],
                "score": item["score"],
                "reason": reason,
                "category": course.get("category", "General"),
                "level": course.get("level", "All Levels"),
                "provider": course.get("provider", "Skill Bridge Academy"),
                "duration": course.get("duration", "Self-paced"),
                "description": course.get("description", ""),
                "url": course.get("url", ""),
                "skills": list(course.get("skills", [])),
                "interests": list(course.get("interests", [])),
                "matched_skills": matched_skills,
                "matched_interests": matched_interests,
            }
        )
    return enriched


def get_recommendations(
    skills: Any,
    interests: Any = None,
    courses: Optional[list[dict[str, Any]]] = None,
) -> list[dict[str, Any]]:
    """Generate enriched course recommendations using the preserved engine."""
    clean_skills = normalize_string_list(skills, "skills")
    clean_interests = normalize_string_list(interests, "interests")
    catalog = get_course_catalog() if courses is None else courses

    raw_results = recommend_courses(clean_skills, clean_interests, catalog)
    return _enrich_recommendations(raw_results, clean_skills, clean_interests, catalog)


def recommend_for_career(
    learner_skills: Any,
    target_role: str,
    interests: Any = None,
    courses: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Run Skill Gap Analysis and recommend courses covering missing skills.

    Reuses ``modules.skill_gap.analyze_skill_gap`` and the preserved
    ``modules.recommendations.engine.recommend_courses`` engine.
    """
    skill_gap_result = analyze_skill_gap(learner_skills, target_role)
    clean_interests = normalize_string_list(interests, "interests")

    # Add the canonical career category as a subtle fallback interest only
    # when the user did not supply custom interests.
    effective_interests = list(clean_interests)
    if not effective_interests:
        role_category = next(
            (
                career.get("category")
                for career in get_career_catalog()
                if career.get("name") == skill_gap_result["target_role"]
            ),
            None,
        )
        if role_category:
            effective_interests.append(role_category)

    missing_skills = skill_gap_result["missing_skills"]
    catalog = COURSE_CATALOG if courses is None else courses

    if missing_skills:
        recommendations = get_recommendations(
            skills=missing_skills,
            interests=effective_interests,
            courses=catalog,
        )
    else:
        recommendations = []

    learning_path = [
        {
            "step": idx,
            "course": rec["course"],
            "level": rec["level"],
            "duration": rec["duration"],
            "target_skills": rec["matched_skills"],
        }
        for idx, rec in enumerate(recommendations, start=1)
    ]

    return {
        "skill_gap": skill_gap_result,
        "interests": clean_interests,
        "recommendations": recommendations,
        "learning_path": learning_path,
    }
