"""Flask Blueprint routes for Module 3: Learning Recommendation System.

Integration instructions for the main team ``app.py``:
    from modules.recommendations import recommendations_bp
    app.register_blueprint(recommendations_bp)

Exposed HTML routes:
    GET  /recommendations                  - Interactive recommendations dashboard.

Exposed JSON API routes:
    GET  /api/recommendations/courses      - Course catalog & available careers.
    POST /api/recommendations/recommend    - Recommend courses by skills & interests.
    POST /api/recommendations/from-skill-gap - Analyze skill gap & build learning path.
"""

from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify, render_template, request

from modules.recommendations.catalog import get_available_interests, get_course_catalog
from modules.recommendations.service import (
    get_recommendations,
    normalize_string_list,
    recommend_for_career,
)
from modules.skill_gap import get_career_catalog

DEFAULT_SAMPLE_ROLE = "Data Analyst"
DEFAULT_SAMPLE_SKILLS = ["Python", "SQL"]

recommendations_bp = Blueprint(
    "recommendations",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/recommendations/static",
)


def _parse_payload() -> tuple[dict[str, Any] | None, tuple[Response, int] | None]:
    """Parse a JSON object body or standard HTML form submission."""
    if request.is_json:
        payload = request.get_json(silent=True)
        if payload is None:
            return None, (jsonify({"error": "Invalid or missing JSON request body."}), 400)
        if not isinstance(payload, dict):
            return None, (jsonify({"error": "Request body must be a JSON object."}), 400)
        return payload, None

    if request.form:
        return dict(request.form), None

    payload = request.get_json(silent=True)
    if payload is None:
        return None, (jsonify({"error": "Invalid or missing JSON request body."}), 400)
    if not isinstance(payload, dict):
        return None, (jsonify({"error": "Request body must be a JSON object."}), 400)
    return payload, None


@recommendations_bp.route("/recommendations", methods=["GET"])
def recommendations_page() -> str:
    """Render the Learning Recommendation System dashboard page."""
    careers = get_career_catalog()
    courses = get_course_catalog()
    available_interests = get_available_interests()

    requested_role = request.args.get("role", "").strip()
    requested_skills = request.args.get("skills", "").strip()
    requested_interests = request.args.get("interests", "").strip()

    initial_role = requested_role or DEFAULT_SAMPLE_ROLE
    initial_skills = (
        normalize_string_list(requested_skills, "skills")
        if requested_role or requested_skills
        else list(DEFAULT_SAMPLE_SKILLS)
    )
    initial_interests = normalize_string_list(requested_interests, "interests")

    try:
        initial_bundle = recommend_for_career(
            learner_skills=initial_skills,
            target_role=initial_role,
            interests=initial_interests,
        )
    except (ValueError, TypeError):
        initial_bundle = recommend_for_career(
            learner_skills=DEFAULT_SAMPLE_SKILLS,
            target_role=DEFAULT_SAMPLE_ROLE,
            interests=[],
        )

    return render_template(
        "recommendations/recommendations.html",
        careers=careers,
        courses=courses,
        available_interests=available_interests,
        initial_bundle=initial_bundle,
    )


@recommendations_bp.route("/api/recommendations/courses", methods=["GET"])
def list_courses_api() -> Response:
    """Return the curated course catalog and Skill Gap career roles."""
    return jsonify(
        {
            "courses": get_course_catalog(),
            "careers": get_career_catalog(),
            "interests": get_available_interests(),
        }
    )


@recommendations_bp.route("/api/recommendations/recommend", methods=["POST"])
def recommend_api() -> tuple[Response, int]:
    """Recommend courses directly from skills and interests.

    Expected JSON body:
        {
            "skills": ["Python", "SQL"],
            "interests": ["Data Science"]
        }
    """
    payload, err = _parse_payload()
    if err is not None:
        return err

    raw_skills = payload.get("skills", [])
    raw_interests = payload.get("interests", [])

    # Keep compatibility with original API contract: reject non-list/non-string inputs.
    try:
        clean_skills = normalize_string_list(raw_skills, "skills")
        clean_interests = normalize_string_list(raw_interests, "interests")
        results = get_recommendations(clean_skills, clean_interests)
    except TypeError as exc:
        return jsonify({"error": str(exc)}), 400

    return (
        jsonify(
            {
                "skills": clean_skills,
                "interests": clean_interests,
                "recommendations": results,
            }
        ),
        200,
    )


@recommendations_bp.route("/api/recommendations/from-skill-gap", methods=["POST"])
def recommend_from_skill_gap_api() -> tuple[Response, int]:
    """Analyze skill gaps for a target career and recommend courses to close them.

    Expected JSON body:
        {
            "target_role": "Data Analyst",
            "learner_skills": ["Python", "SQL"],
            "interests": ["Analytics"]
        }
    """
    payload, err = _parse_payload()
    if err is not None:
        return err

    target_role = payload.get("target_role", "")
    learner_skills = payload.get("learner_skills", [])
    interests = payload.get("interests", [])

    try:
        bundle = recommend_for_career(
            learner_skills=learner_skills,
            target_role=target_role,
            interests=interests,
        )
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(bundle), 200
