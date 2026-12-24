"""Flask Blueprint and REST API routes for Learner Profile Management.

Every API response uses a consistent JSON structure:
  Success: {"success": true, "message": "...", "data": ...}
  Error:   {"success": false, "error": "...", "errors": {...}}  (errors optional)
"""

import sqlite3

from flask import Blueprint, current_app, jsonify, render_template, request

from . import db
from .constants import EDUCATION_LEVELS, SUGGESTED_SKILLS, TARGET_CAREERS, YEARS_OF_STUDY
from .validators import (
    validate_course_payload,
    validate_learner_payload,
    validate_positive_id,
    validate_skill_payload,
)

# A Blueprint keeps Member 1's routes, templates, and static files isolated
# so teammates can register their own blueprints cleanly in app.py.
learner_profile_bp = Blueprint(
    "learner_profile",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static/learner_profile",
)


# ---------------------------------------------------------------------------
# HTML Page Routes (UI served by Flask, powered by the REST API via fetch())
# ---------------------------------------------------------------------------

@learner_profile_bp.route("/", methods=["GET"])
def index_page():
    """Render the Learner Directory and Registration page."""
    return render_template("learner_profile/index.html")


@learner_profile_bp.route("/learners/<learner_id>", methods=["GET"])
def profile_page(learner_id):
    """Render the Learner Profile Dashboard page for a given learner ID."""
    return render_template("learner_profile/profile.html", learner_id=learner_id)


def _active_db_path():
    """Allow app.py (or tests) to configure a DB path without modifying db.py."""
    return current_app.config.get("DB_PATH")


def _success_response(data=None, message="Success.", status_code=200):
    return jsonify({"success": True, "message": message, "data": data}), status_code


def _error_response(message, status_code=400, errors=None):
    body = {"success": False, "error": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status_code


def _get_json_object():
    """Safely parse the request body and ensure it is a JSON object ({...})."""
    if not request.is_json:
        return None, _error_response(
            "Request body must be valid JSON with Content-Type: application/json.",
            400,
        )

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, _error_response(
            "Invalid JSON payload. Send a JSON object such as {\"full_name\": \"...\"}.",
            400,
        )
    return payload, None


# ---------------------------------------------------------------------------
# Metadata / Options Endpoint
# ---------------------------------------------------------------------------

@learner_profile_bp.route("/api/careers", methods=["GET"])
def get_options():
    """Return allowed dropdown options and suggested skills."""
    return _success_response(
        data={
            "target_careers": TARGET_CAREERS,
            "education_levels": EDUCATION_LEVELS,
            "years_of_study": YEARS_OF_STUDY,
            "suggested_skills": SUGGESTED_SKILLS,
        },
        message="Options retrieved successfully.",
    )


# ---------------------------------------------------------------------------
# Learner CRUD Endpoints
# ---------------------------------------------------------------------------

@learner_profile_bp.route("/api/learners", methods=["GET"])
def list_learners():
    """Return a list of all registered learners with skill and course counts."""
    try:
        learners = db.list_learners(db_path=_active_db_path())
    except sqlite3.Error:
        current_app.logger.exception("Database error while listing learners.")
        return _error_response("A database error occurred while loading learners.", 500)

    return _success_response(
        data=learners,
        message=f"Retrieved {len(learners)} learner(s).",
    )


@learner_profile_bp.route("/api/learners", methods=["POST"])
def create_learner():
    """Register a new learner profile."""
    payload, error = _get_json_object()
    if error:
        return error

    cleaned, errors = validate_learner_payload(payload)
    if errors:
        return _error_response("Validation failed.", 400, errors=errors)

    try:
        profile = db.create_learner(cleaned, db_path=_active_db_path())
    except db.DuplicateEntryError as exc:
        return _error_response(str(exc), 409)
    except sqlite3.Error:
        current_app.logger.exception("Database error while creating learner.")
        return _error_response("A database error occurred while creating the learner.", 500)

    return _success_response(
        data=profile,
        message="Learner profile created successfully.",
        status_code=201,
    )


@learner_profile_bp.route("/api/learners/<learner_id>", methods=["GET"])
def get_learner(learner_id):
    """Fetch one learner's complete profile by ID."""
    parsed_id, id_error = validate_positive_id(learner_id, label="Learner ID")
    if id_error:
        return _error_response(id_error, 400)

    try:
        profile = db.get_learner_profile(parsed_id, db_path=_active_db_path())
    except sqlite3.Error:
        current_app.logger.exception("Database error while fetching learner.")
        return _error_response("A database error occurred while fetching the learner.", 500)

    if profile is None:
        return _error_response(f"Learner with ID {parsed_id} was not found.", 404)

    return _success_response(
        data=profile,
        message="Learner profile retrieved successfully.",
    )


@learner_profile_bp.route("/api/learners/<learner_id>", methods=["PUT"])
def update_learner(learner_id):
    """Update an existing learner's details and target career."""
    parsed_id, id_error = validate_positive_id(learner_id, label="Learner ID")
    if id_error:
        return _error_response(id_error, 400)

    payload, error = _get_json_object()
    if error:
        return error

    cleaned, errors = validate_learner_payload(payload)
    if errors:
        return _error_response("Validation failed.", 400, errors=errors)

    try:
        updated = db.update_learner(parsed_id, cleaned, db_path=_active_db_path())
    except db.DuplicateEntryError as exc:
        return _error_response(str(exc), 409)
    except sqlite3.Error:
        current_app.logger.exception("Database error while updating learner.")
        return _error_response("A database error occurred while updating the learner.", 500)

    if updated is None:
        return _error_response(f"Learner with ID {parsed_id} was not found.", 404)

    return _success_response(
        data=updated,
        message="Learner profile updated successfully.",
    )


@learner_profile_bp.route("/api/learners/<learner_id>", methods=["DELETE"])
def delete_learner(learner_id):
    """Delete a learner profile along with their skills and completed courses."""
    parsed_id, id_error = validate_positive_id(learner_id, label="Learner ID")
    if id_error:
        return _error_response(id_error, 400)

    try:
        deleted = db.delete_learner(parsed_id, db_path=_active_db_path())
    except sqlite3.Error:
        current_app.logger.exception("Database error while deleting learner.")
        return _error_response("A database error occurred while deleting the learner.", 500)

    if not deleted:
        return _error_response(f"Learner with ID {parsed_id} was not found.", 404)

    return _success_response(
        data={"id": parsed_id},
        message="Learner profile deleted successfully.",
    )


# ---------------------------------------------------------------------------
# Skill Endpoints
# ---------------------------------------------------------------------------

@learner_profile_bp.route("/api/learners/<learner_id>/skills", methods=["POST"])
def add_skill(learner_id):
    """Add an existing technical skill to a learner's profile."""
    parsed_id, id_error = validate_positive_id(learner_id, label="Learner ID")
    if id_error:
        return _error_response(id_error, 400)

    payload, error = _get_json_object()
    if error:
        return error

    cleaned, errors = validate_skill_payload(payload)
    if errors:
        return _error_response("Validation failed.", 400, errors=errors)

    try:
        skill = db.add_skill(parsed_id, cleaned["skill_name"], db_path=_active_db_path())
    except db.DuplicateEntryError as exc:
        return _error_response(str(exc), 409)
    except sqlite3.Error:
        current_app.logger.exception("Database error while adding skill.")
        return _error_response("A database error occurred while adding the skill.", 500)

    if skill is None:
        return _error_response(f"Learner with ID {parsed_id} was not found.", 404)

    return _success_response(
        data=skill,
        message="Skill added successfully.",
        status_code=201,
    )


@learner_profile_bp.route(
    "/api/learners/<learner_id>/skills/<skill_id>", methods=["DELETE"]
)
def remove_skill(learner_id, skill_id):
    """Remove a skill from a learner's profile."""
    parsed_learner_id, learner_err = validate_positive_id(learner_id, label="Learner ID")
    if learner_err:
        return _error_response(learner_err, 400)

    parsed_skill_id, skill_err = validate_positive_id(skill_id, label="Skill ID")
    if skill_err:
        return _error_response(skill_err, 400)

    try:
        profile = db.get_learner_profile(parsed_learner_id, db_path=_active_db_path())
        if profile is None:
            return _error_response(f"Learner with ID {parsed_learner_id} was not found.", 404)

        removed = db.remove_skill(
            parsed_learner_id, parsed_skill_id, db_path=_active_db_path()
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error while removing skill.")
        return _error_response("A database error occurred while removing the skill.", 500)

    if not removed:
        return _error_response(
            f"Skill with ID {parsed_skill_id} was not found for learner {parsed_learner_id}.",
            404,
        )

    return _success_response(
        data={"learner_id": parsed_learner_id, "skill_id": parsed_skill_id},
        message="Skill removed successfully.",
    )


# ---------------------------------------------------------------------------
# Completed Course Endpoints
# ---------------------------------------------------------------------------

@learner_profile_bp.route("/api/learners/<learner_id>/courses", methods=["POST"])
def add_course(learner_id):
    """Add a completed course to a learner's profile."""
    parsed_id, id_error = validate_positive_id(learner_id, label="Learner ID")
    if id_error:
        return _error_response(id_error, 400)

    payload, error = _get_json_object()
    if error:
        return error

    cleaned, errors = validate_course_payload(payload)
    if errors:
        return _error_response("Validation failed.", 400, errors=errors)

    try:
        course = db.add_course(
            parsed_id,
            cleaned["course_name"],
            provider=cleaned["provider"],
            completed_on=cleaned["completed_on"],
            db_path=_active_db_path(),
        )
    except db.DuplicateEntryError as exc:
        return _error_response(str(exc), 409)
    except sqlite3.Error:
        current_app.logger.exception("Database error while adding course.")
        return _error_response("A database error occurred while adding the course.", 500)

    if course is None:
        return _error_response(f"Learner with ID {parsed_id} was not found.", 404)

    return _success_response(
        data=course,
        message="Completed course added successfully.",
        status_code=201,
    )


@learner_profile_bp.route(
    "/api/learners/<learner_id>/courses/<course_id>", methods=["DELETE"]
)
def remove_course(learner_id, course_id):
    """Remove a completed course from a learner's profile."""
    parsed_learner_id, learner_err = validate_positive_id(learner_id, label="Learner ID")
    if learner_err:
        return _error_response(learner_err, 400)

    parsed_course_id, course_err = validate_positive_id(course_id, label="Course ID")
    if course_err:
        return _error_response(course_err, 400)

    try:
        profile = db.get_learner_profile(parsed_learner_id, db_path=_active_db_path())
        if profile is None:
            return _error_response(f"Learner with ID {parsed_learner_id} was not found.", 404)

        removed = db.remove_course(
            parsed_learner_id, parsed_course_id, db_path=_active_db_path()
        )
    except sqlite3.Error:
        current_app.logger.exception("Database error while removing course.")
        return _error_response("A database error occurred while removing the course.", 500)

    if not removed:
        return _error_response(
            f"Course with ID {parsed_course_id} was not found for learner {parsed_learner_id}.",
            404,
        )

    return _success_response(
        data={"learner_id": parsed_learner_id, "course_id": parsed_course_id},
        message="Completed course removed successfully.",
    )
