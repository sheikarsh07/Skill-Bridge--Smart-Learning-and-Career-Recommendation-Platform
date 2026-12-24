"""Standalone Flask runner for testing Module 3 (Learning Recommendations).

Note for team integration:
    When integrating into the full 4-member Skill Bridge platform, do NOT copy
    or overwrite root ``app.py``. Simply register ``recommendations_bp`` inside
    the main Flask application factory:

        from modules.recommendations import recommendations_bp
        app.register_blueprint(recommendations_bp)
"""

from __future__ import annotations

import os
from typing import Optional

from flask import Flask, jsonify, redirect, url_for

from modules.recommendations import recommendations_bp


def create_app() -> Flask:
    """Create and configure the standalone Flask application for Module 3."""
    app = Flask(__name__)
    app.register_blueprint(recommendations_bp)

    @app.route("/")
    def home():
        """Redirect standalone root URL to the recommendations dashboard."""
        return redirect(url_for("recommendations.recommendations_page"))

    @app.route("/health")
    def health_check():
        """Simple health endpoint for smoke testing."""
        return jsonify({"status": "ok", "module": "recommendations"})

    return app


def _is_debug_enabled(raw_value: Optional[str]) -> bool:
    if raw_value is None:
        return False
    return raw_value.strip().lower() in ("1", "true", "yes", "on")


if __name__ == "__main__":
    application = create_app()
    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5002"))
    debug = _is_debug_enabled(os.environ.get("FLASK_DEBUG"))
    application.run(host=host, port=port, debug=debug)
