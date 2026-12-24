"""SQLite database layer for the Learner Profile Management module.

All database reads and writes live here so the rest of the application
(and other SkillBridge team modules) never have to write raw SQL.
"""

from contextlib import contextmanager
from datetime import datetime
import os
import sqlite3

# Default path: <project_root>/data/skillbridge.db
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)
DEFAULT_DB_PATH = os.path.join(PROJECT_ROOT, "data", "skillbridge.db")


class DuplicateEntryError(Exception):
    """Raised when trying to insert a record that already exists."""


def _now_iso():
    """Return the current local timestamp as a readable ISO string."""
    return datetime.now().isoformat(timespec="seconds")


def get_db_path(db_path=None):
    """Resolve which SQLite file to use.

    Priority:
      1. Explicit db_path argument (useful for tests)
      2. SKILLBRIDGE_DB_PATH environment variable (useful for team integration)
      3. Default data/skillbridge.db inside the project folder
    """
    return db_path or os.environ.get("SKILLBRIDGE_DB_PATH") or DEFAULT_DB_PATH


@contextmanager
def get_connection(db_path=None):
    """Open a SQLite connection, commit on success, and always close it."""
    path = get_db_path(db_path)
    parent_dir = os.path.dirname(path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row  # Access columns by name (row["full_name"])
    conn.execute("PRAGMA foreign_keys = ON;")  # Enforce foreign keys in SQLite
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path=None):
    """Create the Learner Profile tables if they do not exist yet."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS learners (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                phone TEXT,
                education_level TEXT,
                institution TEXT,
                year_of_study TEXT,
                target_career TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS learner_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                learner_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE (learner_id, skill_name COLLATE NOCASE),
                FOREIGN KEY (learner_id) REFERENCES learners(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS completed_courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                learner_id INTEGER NOT NULL,
                course_name TEXT NOT NULL,
                provider TEXT,
                completed_on TEXT,
                created_at TEXT NOT NULL,
                UNIQUE (learner_id, course_name COLLATE NOCASE),
                FOREIGN KEY (learner_id) REFERENCES learners(id) ON DELETE CASCADE
            );
            """
        )


def _touch_learner(conn, learner_id):
    """Update the learner's updated_at timestamp whenever skills/courses change."""
    conn.execute(
        "UPDATE learners SET updated_at = ? WHERE id = ?",
        (_now_iso(), learner_id),
    )


def create_learner(data, db_path=None):
    """Insert a new learner and return their full profile dictionary."""
    now = _now_iso()
    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO learners (
                    full_name, email, phone, education_level,
                    institution, year_of_study, target_career,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["full_name"],
                    data["email"],
                    data.get("phone"),
                    data.get("education_level"),
                    data.get("institution"),
                    data.get("year_of_study"),
                    data["target_career"],
                    now,
                    now,
                ),
            )
            learner_id = cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        raise DuplicateEntryError(
            "A learner with this email address is already registered."
        ) from exc

    return get_learner_profile(learner_id, db_path=db_path)


def list_learners(db_path=None):
    """Return all registered learners with counts of skills and courses."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                l.id,
                l.full_name,
                l.email,
                l.phone,
                l.education_level,
                l.institution,
                l.year_of_study,
                l.target_career,
                l.created_at,
                l.updated_at,
                (SELECT COUNT(*) FROM learner_skills s WHERE s.learner_id = l.id) AS skill_count,
                (SELECT COUNT(*) FROM completed_courses c WHERE c.learner_id = l.id) AS course_count
            FROM learners l
            ORDER BY l.updated_at DESC, l.id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def get_learner_profile(learner_id, db_path=None):
    """Return one learner's complete profile, or None if not found.

    The returned dictionary is structured so other SkillBridge modules
    (skill-gap analysis, course recommendations, progress tracking)
    can consume it directly.
    """
    with get_connection(db_path) as conn:
        learner_row = conn.execute(
            "SELECT * FROM learners WHERE id = ?",
            (learner_id,),
        ).fetchone()

        if learner_row is None:
            return None

        skill_rows = conn.execute(
            """
            SELECT id, skill_name, created_at
            FROM learner_skills
            WHERE learner_id = ?
            ORDER BY skill_name COLLATE NOCASE ASC
            """,
            (learner_id,),
        ).fetchall()

        course_rows = conn.execute(
            """
            SELECT id, course_name, provider, completed_on, created_at
            FROM completed_courses
            WHERE learner_id = ?
            ORDER BY completed_on DESC, id DESC
            """,
            (learner_id,),
        ).fetchall()

    profile = dict(learner_row)
    profile["skills"] = [dict(row) for row in skill_rows]
    # Simple string list for easy integration with skill-gap comparison
    profile["skill_names"] = [row["skill_name"] for row in skill_rows]
    profile["completed_courses"] = [dict(row) for row in course_rows]
    return profile


def update_learner(learner_id, data, db_path=None):
    """Update an existing learner's details and target career.

    Returns the updated profile, or None if the learner does not exist.
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                UPDATE learners
                SET full_name = ?,
                    email = ?,
                    phone = ?,
                    education_level = ?,
                    institution = ?,
                    year_of_study = ?,
                    target_career = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    data["full_name"],
                    data["email"],
                    data.get("phone"),
                    data.get("education_level"),
                    data.get("institution"),
                    data.get("year_of_study"),
                    data["target_career"],
                    _now_iso(),
                    learner_id,
                ),
            )
            if cursor.rowcount == 0:
                return None
    except sqlite3.IntegrityError as exc:
        raise DuplicateEntryError(
            "Another learner is already using this email address."
        ) from exc

    return get_learner_profile(learner_id, db_path=db_path)


def delete_learner(learner_id, db_path=None):
    """Delete a learner and (via ON DELETE CASCADE) their skills and courses."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM learners WHERE id = ?",
            (learner_id,),
        )
        return cursor.rowcount > 0


def add_skill(learner_id, skill_name, db_path=None):
    """Add a skill for a learner. Returns the skill dict, or None if learner missing."""
    try:
        with get_connection(db_path) as conn:
            exists = conn.execute(
                "SELECT id FROM learners WHERE id = ?",
                (learner_id,),
            ).fetchone()
            if exists is None:
                return None

            now = _now_iso()
            cursor = conn.execute(
                """
                INSERT INTO learner_skills (learner_id, skill_name, created_at)
                VALUES (?, ?, ?)
                """,
                (learner_id, skill_name, now),
            )
            _touch_learner(conn, learner_id)
            return {
                "id": cursor.lastrowid,
                "skill_name": skill_name,
                "created_at": now,
            }
    except sqlite3.IntegrityError as exc:
        raise DuplicateEntryError(
            f"Skill '{skill_name}' is already on this profile."
        ) from exc


def remove_skill(learner_id, skill_id, db_path=None):
    """Remove a skill belonging to a learner. Returns True if deleted."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM learner_skills WHERE id = ? AND learner_id = ?",
            (skill_id, learner_id),
        )
        if cursor.rowcount > 0:
            _touch_learner(conn, learner_id)
            return True
        return False


def add_course(learner_id, course_name, provider=None, completed_on=None, db_path=None):
    """Add a completed course for a learner. Returns the course dict, or None if missing."""
    try:
        with get_connection(db_path) as conn:
            exists = conn.execute(
                "SELECT id FROM learners WHERE id = ?",
                (learner_id,),
            ).fetchone()
            if exists is None:
                return None

            now = _now_iso()
            cursor = conn.execute(
                """
                INSERT INTO completed_courses (
                    learner_id, course_name, provider, completed_on, created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (learner_id, course_name, provider, completed_on, now),
            )
            _touch_learner(conn, learner_id)
            return {
                "id": cursor.lastrowid,
                "course_name": course_name,
                "provider": provider,
                "completed_on": completed_on,
                "created_at": now,
            }
    except sqlite3.IntegrityError as exc:
        raise DuplicateEntryError(
            f"Course '{course_name}' is already on this profile."
        ) from exc


def remove_course(learner_id, course_id, db_path=None):
    """Remove a completed course belonging to a learner. Returns True if deleted."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM completed_courses WHERE id = ? AND learner_id = ?",
            (course_id, learner_id),
        )
        if cursor.rowcount > 0:
            _touch_learner(conn, learner_id)
            return True
        return False
