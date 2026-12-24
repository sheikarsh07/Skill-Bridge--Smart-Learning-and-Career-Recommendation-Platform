"""Flask Blueprint routes for Module 2: Skill Gap Analysis.

Integration instructions for the main team app.py:
    from modules.skill_gap import skill_gap_bp
    app.register_blueprint(skill_gap_bp)

Exposed routes:
    GET  /skill-gap               - Interactive Skill Gap Analysis dashboard.
    GET  /api/skill-gap/careers   - JSON list of careers and required skills.
    POST /api/skill-gap/analyze   - JSON API to compare learner skills vs role.
"""

from flask import Blueprint, jsonify, render_template, request

from .analysis import analyze_skill_gap
from .career_data import get_career_catalog

# Blueprint stays self-contained so it never conflicts with teammates' routes.
skill_gap_bp = Blueprint("skill_gap", __name__)

# Mock learner data used ONLY for independent demonstration/testing.
# In the integrated platform, Learner Profile Management can pass real skills.
SAMPLE_LEARNER_DATA = {
    "target_role": "Data Analyst",
    "learner_skills": ["Python", "SQL", "Excel", "Docker"],
}


@skill_gap_bp.route("/skill-gap", methods=["GET"])
def skill_gap_page():
    """Render the Skill Gap Analysis dashboard page."""
    careers = get_career_catalog()

    # Optional query parameters allow other modules to link directly here, e.g.:
    # /skill-gap?role=Web+Developer&skills=HTML,CSS,Git
    requested_role = request.args.get("role", "").strip()
    requested_skills = request.args.get("skills", "").strip()

    if requested_role:
        initial_role = requested_role
        initial_skills = requested_skills
    else:
        initial_role = SAMPLE_LEARNER_DATA["target_role"]
        initial_skills = SAMPLE_LEARNER_DATA["learner_skills"]

    try:
        initial_analysis = analyze_skill_gap(initial_skills, initial_role)
    except (ValueError, TypeError):
        # Fallback cleanly to the default sample role if query params are invalid.
        initial_role = SAMPLE_LEARNER_DATA["target_role"]
        initial_skills = SAMPLE_LEARNER_DATA["learner_skills"]
        initial_analysis = analyze_skill_gap(initial_skills, initial_role)

    initial_category = next(
        (
            career["category"]
            for career in careers
            if career["name"] == initial_analysis["target_role"]
        ),
        "Career Track",
    )

    return render_template(
        "skill_gap.html",
        careers=careers,
        initial_analysis=initial_analysis,
        initial_category=initial_category,
        sample_profile=SAMPLE_LEARNER_DATA,
    )


@skill_gap_bp.route("/api/skill-gap/careers", methods=["GET"])
def list_careers():
    """Return all predefined career roles and their required entry-level skills."""
    return jsonify({"careers": get_career_catalog()})


@skill_gap_bp.route("/api/skill-gap/analyze", methods=["POST"])
def analyze_skills_api():
    """Analyze a learner's skills against a selected target career.

    Expected JSON body:
        {
            "target_role": "Data Analyst",
            "learner_skills": ["Python", "SQL"]
        }

    Also accepts a comma-separated string for ``learner_skills`` and standard
    HTML form submissions for easy testing.
    """
    payload = request.get_json(silent=True)

    if payload is None:
        if request.form:
            target_role = request.form.get("target_role", "")
            learner_skills = request.form.get("learner_skills", "")
        else:
            return jsonify({"error": "Invalid or missing JSON request body."}), 400
    elif not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400
    else:
        target_role = payload.get("target_role", "")
        learner_skills = payload.get("learner_skills", [])

    try:
        result = analyze_skill_gap(learner_skills, target_role)
    except (ValueError, TypeError) as error:
        return jsonify({"error": str(error)}), 400

    return jsonify(result), 200
