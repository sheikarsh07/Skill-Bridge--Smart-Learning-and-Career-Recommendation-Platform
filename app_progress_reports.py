"""Standalone Flask runner for testing Module 4 (Progress Tracking & Reports).

Note for team integration:
    When integrating into the full 4-member Skill Bridge platform, you do NOT
    need to copy this file or overwrite the root ``app.py``. Simply register
    ``progress_reports_bp`` inside the main Flask application:

        from modules.progress_reports import progress_reports_bp
        app.register_blueprint(progress_reports_bp)
"""

from __future__ import annotations

import os
from typing import Optional

from flask import Flask, jsonify, redirect, url_for

from modules.progress_reports import init_db, progress_reports_bp
from modules.progress_reports.database import DB_ENV_VAR, DbPathLike


def create_app(db_path: DbPathLike = None) -> Flask:
    """Create and configure the standalone Flask application for Module 4."""
    app = Flask(__name__)

    if db_path is not None:
        app.config[DB_ENV_VAR] = str(db_path)

    init_db(app.config.get(DB_ENV_VAR))
    app.register_blueprint(progress_reports_bp)

    @app.route("/")
    def home():
        """Redirect the standalone root URL to the Progress Tracking dashboard."""
        return redirect(url_for("progress_reports.progress_dashboard_page"))

    @app.route("/health")
    def health_check():
        """Simple health endpoint for smoke testing."""
        return jsonify({"status": "ok", "module": "progress_reports"})

    return app


def _is_debug_enabled(raw_value: Optional[str]) -> bool:
    if raw_value is None:
        return True
    return raw_value.strip().lower() in ("1", "true", "yes", "on")


if __name__ == "__main__":
    application = create_app()
    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5001"))
    debug = _is_debug_enabled(os.environ.get("FLASK_DEBUG"))
    application.run(host=host, port=port, debug=debug)
