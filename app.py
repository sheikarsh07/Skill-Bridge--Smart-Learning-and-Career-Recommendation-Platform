"""Starter Flask application for SkillBridge.

Member 1 registers the Learner Profile Management blueprint here.
Other team members can register their own blueprints below without
changing Member 1's code.
"""

from flask import Flask, jsonify

from modules.learner_profile.db import init_db
from modules.learner_profile.routes import learner_profile_bp


def create_app(db_path=None):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    if db_path is not None:
        app.config["DB_PATH"] = db_path

    # Reuse the single SQLite database schema from db.py
    init_db(db_path=db_path)

    # Register Member 1's module
    app.register_blueprint(learner_profile_bp)

    # Future team modules plug in right here:
    # app.register_blueprint(skill_gap_bp)
    # app.register_blueprint(recommendations_bp)
    # app.register_blueprint(progress_tracking_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify(
            {
                "success": True,
                "message": "SkillBridge API is running.",
                "data": {"status": "ok"},
            }
        ), 200

    # Ensure common HTTP errors always return consistent JSON (never HTML crash pages)
    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify({"success": False, "error": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify(
            {"success": False, "error": "HTTP method not allowed for this endpoint."}
        ), 405

    @app.errorhandler(500)
    def handle_internal_error(_error):
        return jsonify(
            {"success": False, "error": "An unexpected server error occurred."}
        ), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
