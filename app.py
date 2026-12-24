"""Main Flask application for SkillBridge."""

import os

from flask import Flask, jsonify

from modules.learner_profile.db import init_db
from modules.learner_profile.routes import learner_profile_bp
from modules.progress_reports import progress_reports_bp
from modules.progress_reports.database import (
    DB_ENV_VAR as PROGRESS_REPORTS_DB_ENV_VAR,
    init_db as init_progress_db,
)
from modules.recommendations import recommendations_bp
from modules.skill_gap import skill_gap_bp


def create_app(db_path=None):
    """Create and configure the Flask application."""

    app = Flask(__name__)

    if db_path is not None:
        app.config["DB_PATH"] = db_path
        app.config[PROGRESS_REPORTS_DB_ENV_VAR] = str(db_path)
    elif os.environ.get(PROGRESS_REPORTS_DB_ENV_VAR):
        app.config[PROGRESS_REPORTS_DB_ENV_VAR] = os.environ[PROGRESS_REPORTS_DB_ENV_VAR]

    # Initialize the shared SQLite database and Progress Reports schema
    init_db(db_path=db_path)
    init_progress_db(db_path=app.config.get(PROGRESS_REPORTS_DB_ENV_VAR))

    # Register all four team modules
    # learner_profile_bp provides the canonical "/" landing page (Learner Directory)
    app.register_blueprint(learner_profile_bp)
    app.register_blueprint(skill_gap_bp)
    app.register_blueprint(recommendations_bp)
    app.register_blueprint(progress_reports_bp)

    # API health check
    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "success": True,
            "message": "SkillBridge API is running.",
            "data": {
                "status": "ok"
            }
        }), 200

    # General health endpoint
    @app.route("/health")
    def health():
        return {
            "status": "ok",
            "module": "skillbridge"
        }, 200

    # Handle 404 errors
    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify({
            "success": False,
            "error": "Endpoint not found."
        }), 404

    # Handle 405 errors
    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify({
            "success": False,
            "error": "HTTP method not allowed for this endpoint."
        }), 405

    # Handle 500 errors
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
