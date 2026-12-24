"""Main Flask application for SkillBridge.

Connects all four team modules onto a single server (port 5000) backed by
one shared SQLite database (data/skillbridge.db):
  - Module 1: Learner Profile Management  (/)
  - Module 2: Skill Gap Analysis          (/skill-gap)
  - Module 3: Learning Recommendations    (/recommendations)
  - Module 4: Progress Tracking & Reports (/progress-reports)
"""

import os

from flask import Flask, jsonify, request

from modules.learner_profile.db import get_db_path, init_db
from modules.learner_profile.routes import learner_profile_bp
from modules.progress_reports import init_db as init_progress_db, progress_reports_bp
from modules.progress_reports.database import DB_ENV_VAR as PROGRESS_DB_ENV_VAR
from modules.recommendations import recommendations_bp
from modules.recommendations.engine import recommend_courses
from modules.skill_gap import skill_gap_bp


# Course data kept for backwards compatibility with POST /recommend
courses = [
    {
        "name": "Python Programming",
        "skills": ["Python", "Programming"],
        "interests": ["Software Development", "AI"]
    },
    {
        "name": "Data Science",
        "skills": ["Python", "SQL", "Statistics"],
        "interests": ["Data Science", "Machine Learning"]
    },
    {
        "name": "Web Development",
        "skills": ["HTML", "CSS", "JavaScript"],
        "interests": ["Web Development"]
    },
    {
        "name": "Machine Learning",
        "skills": ["Python", "Statistics"],
        "interests": ["AI", "Machine Learning"]
    }
]


def create_app(db_path=None):
    """Create and configure the integrated SkillBridge Flask application."""

    app = Flask(__name__)

    # Use one shared SQLite file for all DB-backed modules.
    # Module 4 tables are prefixed with "progress_" so they coexist cleanly.
    shared_db_path = get_db_path(db_path)
    if db_path is not None:
        app.config["DB_PATH"] = str(shared_db_path)
    app.config[PROGRESS_DB_ENV_VAR] = str(shared_db_path)

    # Initialize database schemas
    init_db(db_path=shared_db_path)
    init_progress_db(db_path=shared_db_path)

    # Register all four team module blueprints
    app.register_blueprint(learner_profile_bp)
    app.register_blueprint(skill_gap_bp)
    app.register_blueprint(recommendations_bp)
    app.register_blueprint(progress_reports_bp)

    # General health check
    @app.route("/health")
    def health():
        return jsonify({
            "status": "ok",
            "module": "skillbridge"
        }), 200

    # API health check
    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "success": True,
            "message": "SkillBridge API is running.",
            "data": {"status": "ok"}
        }), 200

    # Overall platform status
    @app.route("/api/status")
    def platform_status():
        return jsonify({
            "message": "Welcome to Skill Bridge",
            "status": "Application running",
            "modules": [
                "Learner Profile Management",
                "Skill Gap Analysis",
                "Learning Recommendations",
                "Progress Tracking & Reports"
            ]
        }), 200

    # Legacy course recommendation API (kept for compatibility)
    @app.route("/recommend", methods=["POST"])
    def recommend():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Valid JSON input required"
            }), 400

        skills = data.get("skills", [])
        interests = data.get("interests", [])

        if not isinstance(skills, list) or not isinstance(interests, list):
            return jsonify({
                "error": "Skills and interests must be lists"
            }), 400

        if not all(
            isinstance(item, str)
            for item in skills + interests
        ):
            return jsonify({
                "error": "Skills and interests must contain strings"
            }), 400

        results = recommend_courses(
            skills,
            interests,
            courses
        )

        return jsonify({
            "recommendations": results
        }), 200

    # Error handlers
    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify({
            "success": False,
            "error": "Endpoint not found."
        }), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify({
            "success": False,
            "error": "HTTP method not allowed for this endpoint."
        }), 405

    @app.errorhandler(500)
    def handle_internal_error(_error):
        return jsonify({
            "success": False,
            "error": "An unexpected server error occurred."
        }), 500

    return app


# Create Flask application
app = create_app()


if __name__ == "__main__":
    # Docker-compatible configuration
    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))

    # Debug mode disabled by default
    debug = os.environ.get(
        "FLASK_DEBUG", "false"
    ).lower() == "true"

    app.run(
        host=host,
        port=port,
        debug=debug
    )
