"""Flask Blueprint routes for Module 4: Progress Tracking and Report Generation.

Integration instructions for the main team ``app.py``:
    from modules.progress_reports import progress_reports_bp
    app.register_blueprint(progress_reports_bp)

Exposed HTML routes:
    GET  /progress-reports          - Progress Tracking dashboard page.
    GET  /progress-reports/report   - Printable HTML progress report page.

Exposed JSON / export API routes:
    GET    /api/progress-reports/students
    GET    /api/progress-reports/dashboard?student_id=<id>
    GET    /api/progress-reports/courses?student_id=<id>
    POST   /api/progress-reports/courses
    GET    /api/progress-reports/courses/<course_id>
    PUT    /api/progress-reports/courses/<course_id>
    PATCH  /api/progress-reports/courses/<course_id>
    DELETE /api/progress-reports/courses/<course_id>
    GET    /api/progress-reports/assessments?student_id=<id>[&course_id=<cid>]
    POST   /api/progress-reports/assessments
    DELETE /api/progress-reports/assessments/<assessment_id>
    GET    /api/progress-reports/report?student_id=<id>
    GET    /api/progress-reports/report/csv?student_id=<id>
    GET    /api/progress-reports/report/pdf?student_id=<id>
    GET    /api/progress-reports/report/history?student_id=<id>
"""

from __future__ import annotations

import html
import re
from typing import Any, Optional

from flask import (
    Blueprint,
    Response,
    current_app,
    jsonify,
    render_template,
    request,
)
from jinja2 import TemplateNotFound

from modules.progress_reports.database import DB_ENV_VAR, DbPathLike, STUDENT_ID_FIELD
from modules.progress_reports.progress_service import (
    ALLOWED_ASSESSMENT_TYPES,
    ValidationError,
    add_assessment,
    add_course,
    delete_assessment,
    delete_course,
    get_course_by_id,
    get_dashboard_data,
    get_student_assessments,
    get_student_courses,
    list_students,
    update_course_progress,
    validate_student_id,
)
from modules.progress_reports.report_service import (
    build_student_report_data,
    generate_csv_report,
    generate_pdf_report,
    get_report_history,
    record_report_generation,
)

DEFAULT_DEMO_STUDENT_ID = "STU-001"

progress_reports_bp = Blueprint(
    "progress_reports",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/progress-reports/static",
)


def _get_configured_db_path() -> DbPathLike:
    """Resolve optional DB path override from Flask app config."""
    return current_app.config.get(DB_ENV_VAR)


def _safe_filename_part(student_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", student_id).strip("_")
    return cleaned or "student"


def _parse_request_payload() -> dict[str, Any]:
    """Parse a JSON object body or standard HTML form submission."""
    if request.is_json:
        payload = request.get_json(silent=True)
        if payload is None:
            raise ValidationError("Invalid or missing JSON request body.")
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a JSON object.")
        return payload

    if request.form:
        return dict(request.form)

    payload = request.get_json(silent=True)
    if payload is None:
        raise ValidationError("Invalid or missing JSON request body.")
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    return payload


def _get_required_student_id_query() -> str:
    raw = request.args.get(STUDENT_ID_FIELD)
    return validate_student_id(raw)


def _get_optional_student_id_query() -> Optional[str]:
    raw = request.args.get(STUDENT_ID_FIELD)
    if raw is None or not raw.strip():
        return None
    return validate_student_id(raw)


def _resolve_page_student_id(db_path: DbPathLike) -> str:
    raw = request.args.get(STUDENT_ID_FIELD)
    if raw is not None and raw.strip():
        return validate_student_id(raw)
    existing_students = list_students(db_path=db_path)
    if existing_students:
        return existing_students[0]
    return DEFAULT_DEMO_STUDENT_ID


def _render_fallback_dashboard(dashboard: dict[str, Any]) -> str:
    """Minimal HTML fallback used before full Jinja templates are added."""
    sid = html.escape(dashboard[STUDENT_ID_FIELD])
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<title>Skill Bridge - Progress Tracking</title></head><body>"
        "<h1>Progress Tracking Dashboard</h1>"
        f"<p>Student ID: <strong>{sid}</strong></p>"
        f"<p>Total Courses: {dashboard['total_courses']} | "
        f"Completed: {dashboard['completed_courses']} | "
        f"Ongoing: {dashboard['ongoing_courses']} | "
        f"Pending: {dashboard['pending_courses']}</p>"
        f"<p>Overall Completion: {dashboard['overall_completion']:.2f}% | "
        f"Average Assessment Score: {dashboard['average_assessment_score']:.2f}%</p>"
        f"<p><a href='/progress-reports/report?{STUDENT_ID_FIELD}={sid}'>Printable Report</a> | "
        f"<a href='/api/progress-reports/report/csv?{STUDENT_ID_FIELD}={sid}'>Download CSV</a> | "
        f"<a href='/api/progress-reports/report/pdf?{STUDENT_ID_FIELD}={sid}'>Download PDF</a></p>"
        "</body></html>"
    )


def _render_fallback_report(report_data: dict[str, Any]) -> str:
    """Minimal printable HTML fallback used before full Jinja templates are added."""
    sid = html.escape(report_data[STUDENT_ID_FIELD])
    summary = report_data["summary"]
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<title>Skill Bridge - Progress Report</title></head><body>"
        "<h1>Student Progress Report</h1>"
        f"<p>Student ID: <strong>{sid}</strong> | "
        f"Generated: {html.escape(report_data['generated_at'])}</p>"
        f"<p>Total Courses: {summary['total_courses']} | "
        f"Overall Completion: {summary['overall_completion']:.2f}% | "
        f"Average Assessment Score: {summary['average_assessment_score']:.2f}%</p>"
        "</body></html>"
    )


# ---------------------------------------------------------------------------
# HTML page routes
# ---------------------------------------------------------------------------


@progress_reports_bp.route("/progress-reports", methods=["GET"])
def progress_dashboard_page() -> Response | tuple[Any, int]:
    """Render the Progress Tracking dashboard page."""
    db_path = _get_configured_db_path()
    try:
        student_id = _resolve_page_student_id(db_path)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    dashboard = get_dashboard_data(student_id, db_path=db_path)
    assessments = get_student_assessments(student_id, db_path=db_path)
    students = list_students(db_path=db_path)
    history = get_report_history(student_id, db_path=db_path)

    try:
        return Response(
            render_template(
                "progress_reports/dashboard.html",
                student_id=student_id,
                students=students,
                dashboard=dashboard,
                assessments=assessments,
                assessment_types=ALLOWED_ASSESSMENT_TYPES,
                report_history=history,
            ),
            mimetype="text/html",
        )
    except TemplateNotFound:
        return Response(_render_fallback_dashboard(dashboard), mimetype="text/html")


@progress_reports_bp.route("/progress-reports/report", methods=["GET"])
def printable_report_page() -> Response | tuple[Any, int]:
    """Render a printable HTML student progress report."""
    db_path = _get_configured_db_path()
    try:
        student_id = _resolve_page_student_id(db_path)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    report_data = build_student_report_data(student_id, db_path=db_path)
    record_report_generation(student_id, "html", report_data, db_path=db_path)

    try:
        return Response(
            render_template(
                "progress_reports/report.html",
                report=report_data,
                student_id=student_id,
            ),
            mimetype="text/html",
        )
    except TemplateNotFound:
        return Response(_render_fallback_report(report_data), mimetype="text/html")


# ---------------------------------------------------------------------------
# Student & dashboard API routes
# ---------------------------------------------------------------------------


@progress_reports_bp.route("/api/progress-reports/students", methods=["GET"])
def list_students_api() -> Response:
    """Return distinct student IDs stored in the module database."""
    students = list_students(db_path=_get_configured_db_path())
    return jsonify({"students": students})


@progress_reports_bp.route("/api/progress-reports/dashboard", methods=["GET"])
def dashboard_api() -> Response | tuple[Response, int]:
    """Return dashboard summary metrics and course-wise progress for a student."""
    try:
        student_id = _get_required_student_id_query()
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    dashboard = get_dashboard_data(student_id, db_path=_get_configured_db_path())
    return jsonify(dashboard)


# ---------------------------------------------------------------------------
# Course API routes
# ---------------------------------------------------------------------------


@progress_reports_bp.route("/api/progress-reports/courses", methods=["GET"])
def list_courses_api() -> Response | tuple[Response, int]:
    """List all courses for a given student."""
    try:
        student_id = _get_required_student_id_query()
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    courses = get_student_courses(student_id, db_path=_get_configured_db_path())
    return jsonify({STUDENT_ID_FIELD: student_id, "courses": courses})


@progress_reports_bp.route("/api/progress-reports/courses", methods=["POST"])
def create_course_api() -> tuple[Response, int]:
    """Create a new course progress record for a student."""
    try:
        payload = _parse_request_payload()
        course = add_course(
            student_id=payload.get(STUDENT_ID_FIELD),  # type: ignore[arg-type]
            course_name=payload.get("course_name"),  # type: ignore[arg-type]
            completion_percentage=payload.get("completion_percentage", 0.0),
            course_code=payload.get("course_code"),
            category=payload.get("category") or "General",
            target_skill=payload.get("target_skill"),
            notes=payload.get("notes") or "",
            db_path=_get_configured_db_path(),
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(course), 201


@progress_reports_bp.route("/api/progress-reports/courses/<int:course_id>", methods=["GET"])
def get_course_api(course_id: int) -> Response | tuple[Response, int]:
    """Retrieve a single course by ID."""
    course = get_course_by_id(course_id, db_path=_get_configured_db_path())
    if course is None:
        return jsonify({"error": f"Course with id {course_id} was not found."}), 404
    return jsonify(course)


@progress_reports_bp.route(
    "/api/progress-reports/courses/<int:course_id>",
    methods=["PUT", "PATCH"],
)
def update_course_api(course_id: int) -> Response | tuple[Response, int]:
    """Update a course's completion percentage and optional notes."""
    try:
        payload = _parse_request_payload()
        if "completion_percentage" not in payload:
            raise ValidationError("completion_percentage is required.")
        updated = update_course_progress(
            course_id=course_id,
            completion_percentage=payload.get("completion_percentage"),
            notes=payload.get("notes") if "notes" in payload else None,
            student_id=payload.get(STUDENT_ID_FIELD),
            db_path=_get_configured_db_path(),
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify(updated)


@progress_reports_bp.route("/api/progress-reports/courses/<int:course_id>", methods=["DELETE"])
def delete_course_api(course_id: int) -> Response | tuple[Response, int]:
    """Delete a course (and its assessments)."""
    try:
        student_id = _get_optional_student_id_query()
        deleted = delete_course(
            course_id=course_id,
            student_id=student_id,
            db_path=_get_configured_db_path(),
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if not deleted:
        return jsonify({"error": f"Course with id {course_id} was not found."}), 404
    return jsonify({"deleted": True, "course_id": course_id})


# ---------------------------------------------------------------------------
# Assessment API routes
# ---------------------------------------------------------------------------


@progress_reports_bp.route("/api/progress-reports/assessments", methods=["GET"])
def list_assessments_api() -> Response | tuple[Response, int]:
    """List assessments for a student, optionally filtered by ``course_id``."""
    try:
        student_id = _get_required_student_id_query()
        raw_course_id = request.args.get("course_id")
        course_id: Optional[int] = None
        if raw_course_id is not None and raw_course_id.strip():
            try:
                course_id = int(raw_course_id)
            except ValueError as exc:
                raise ValidationError("course_id must be a valid integer.") from exc
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    assessments = get_student_assessments(
        student_id,
        course_id=course_id,
        db_path=_get_configured_db_path(),
    )
    return jsonify({STUDENT_ID_FIELD: student_id, "assessments": assessments})


@progress_reports_bp.route("/api/progress-reports/assessments", methods=["POST"])
def create_assessment_api() -> tuple[Response, int]:
    """Record a new assessment score for a student's course."""
    try:
        payload = _parse_request_payload()
        raw_course_id = payload.get("course_id")
        if raw_course_id is None or isinstance(raw_course_id, bool):
            raise ValidationError("course_id must be a valid integer.")
        try:
            course_id = int(raw_course_id)
        except (TypeError, ValueError) as exc:
            raise ValidationError("course_id must be a valid integer.") from exc

        assessment = add_assessment(
            student_id=payload.get(STUDENT_ID_FIELD),  # type: ignore[arg-type]
            course_id=course_id,
            assessment_title=payload.get("assessment_title"),  # type: ignore[arg-type]
            obtained_marks=payload.get("obtained_marks"),
            total_marks=payload.get("total_marks"),
            assessment_type=payload.get("assessment_type") or "Quiz",
            assessment_date=payload.get("assessment_date"),
            remarks=payload.get("remarks") or "",
            db_path=_get_configured_db_path(),
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify(assessment), 201


@progress_reports_bp.route(
    "/api/progress-reports/assessments/<int:assessment_id>",
    methods=["DELETE"],
)
def delete_assessment_api(assessment_id: int) -> Response | tuple[Response, int]:
    """Delete an assessment record by ID."""
    deleted = delete_assessment(assessment_id, db_path=_get_configured_db_path())
    if not deleted:
        return jsonify({"error": f"Assessment with id {assessment_id} was not found."}), 404
    return jsonify({"deleted": True, "assessment_id": assessment_id})


# ---------------------------------------------------------------------------
# Report generation & export API routes
# ---------------------------------------------------------------------------


@progress_reports_bp.route("/api/progress-reports/report", methods=["GET"])
def student_report_api() -> Response | tuple[Response, int]:
    """Return structured JSON report data for a student."""
    try:
        student_id = _get_required_student_id_query()
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    report_data = build_student_report_data(student_id, db_path=_get_configured_db_path())
    return jsonify(report_data)


@progress_reports_bp.route("/api/progress-reports/report/csv", methods=["GET"])
def download_csv_report_api() -> Response | tuple[Response, int]:
    """Generate and download a student progress report as UTF-8 CSV."""
    db_path = _get_configured_db_path()
    try:
        student_id = _get_required_student_id_query()
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    report_data = build_student_report_data(student_id, db_path=db_path)
    csv_bytes = generate_csv_report(report_data)
    record_report_generation(student_id, "csv", report_data, db_path=db_path)

    filename = f"progress_report_{_safe_filename_part(student_id)}.csv"
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@progress_reports_bp.route("/api/progress-reports/report/pdf", methods=["GET"])
def download_pdf_report_api() -> Response | tuple[Response, int]:
    """Generate and download a student progress report as a PDF document."""
    db_path = _get_configured_db_path()
    try:
        student_id = _get_required_student_id_query()
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    report_data = build_student_report_data(student_id, db_path=db_path)
    pdf_bytes = generate_pdf_report(report_data)
    record_report_generation(student_id, "pdf", report_data, db_path=db_path)

    filename = f"progress_report_{_safe_filename_part(student_id)}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@progress_reports_bp.route("/api/progress-reports/report/history", methods=["GET"])
def report_history_api() -> Response | tuple[Response, int]:
    """Return previously generated report log entries for a student."""
    try:
        student_id = _get_required_student_id_query()
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    history = get_report_history(student_id, db_path=_get_configured_db_path())
    return jsonify({STUDENT_ID_FIELD: student_id, "history": history})
