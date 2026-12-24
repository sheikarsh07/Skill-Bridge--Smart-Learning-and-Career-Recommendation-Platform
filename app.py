"""Standalone Flask runner for testing Module 2 (Skill Gap Analysis).

Note for team integration:
    When integrating into the full 4-member platform, you do NOT need to copy
    this file. Simply register ``skill_gap_bp`` inside the main Flask app:

        from modules.skill_gap import skill_gap_bp
        app.register_blueprint(skill_gap_bp)
"""

import os

from flask import Flask, redirect, url_for

from modules.skill_gap import skill_gap_bp


def create_app():
    """Create and configure the standalone Flask application."""
    app = Flask(__name__)
    app.register_blueprint(skill_gap_bp)

    @app.route("/")
    def home():
        """Redirect the standalone root URL to the Skill Gap dashboard."""
        return redirect(url_for("skill_gap.skill_gap_page"))

    @app.route("/health")
    def health_check():
        """Simple health endpoint for container and smoke testing."""
        return {"status": "ok", "module": "skill_gap"}, 200

    return app


app = create_app()


if __name__ == "__main__":
    # Respect PORT, FLASK_HOST, and FLASK_DEBUG environment variables for Docker compatibility.
    # Debug mode defaults to False so the interactive debugger is never exposed accidentally.
    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host=host, port=port, debug=debug)
