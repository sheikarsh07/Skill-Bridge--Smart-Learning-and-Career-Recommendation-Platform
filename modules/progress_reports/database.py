"""Module-local SQLite database configuration and schema initialization.

All tables are prefixed with ``progress_`` so this module can coexist cleanly
if the team later merges into a single shared SQLite database.

The student identifier column name is centralized in ``STUDENT_ID_FIELD`` so
it can be adapted easily once the team finalizes ``student_id`` vs
``learner_id``.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Union

MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = MODULE_DIR / "progress_reports.db"
DB_ENV_VAR = "PROGRESS_REPORTS_DB_PATH"

# Single place defining the student identifier field used in API/report dicts.
STUDENT_ID_FIELD = "student_id"

DbPathLike = Optional[Union[str, Path]]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS progress_courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    course_code TEXT,
    course_name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'General',
    target_skill TEXT,
    completion_percentage REAL NOT NULL DEFAULT 0.0
        CHECK (completion_percentage >= 0.0 AND completion_percentage <= 100.0),
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Ongoing', 'Completed')),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_progress_courses_student_code
    ON progress_courses (student_id, course_code)
    WHERE course_code IS NOT NULL AND course_code != '';

CREATE INDEX IF NOT EXISTS idx_progress_courses_student
    ON progress_courses (student_id);

CREATE TABLE IF NOT EXISTS progress_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    course_id INTEGER NOT NULL,
    assessment_title TEXT NOT NULL,
    assessment_type TEXT NOT NULL DEFAULT 'Quiz',
    obtained_marks REAL NOT NULL CHECK (obtained_marks >= 0.0),
    total_marks REAL NOT NULL CHECK (total_marks > 0.0),
    percentage REAL NOT NULL CHECK (percentage >= 0.0 AND percentage <= 100.0),
    assessment_date TEXT NOT NULL,
    remarks TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES progress_courses (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_progress_assessments_student
    ON progress_assessments (student_id);

CREATE INDEX IF NOT EXISTS idx_progress_assessments_course
    ON progress_assessments (course_id);

CREATE TABLE IF NOT EXISTS progress_report_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    report_format TEXT NOT NULL CHECK (report_format IN ('html', 'pdf', 'csv')),
    generated_at TEXT NOT NULL,
    overall_completion REAL NOT NULL DEFAULT 0.0,
    average_score REAL NOT NULL DEFAULT 0.0,
    total_courses INTEGER NOT NULL DEFAULT 0,
    total_assessments INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_progress_report_history_student
    ON progress_report_history (student_id);
"""


def get_db_path(db_path: DbPathLike = None) -> Path:
    """Resolve the SQLite database path.

    Priority:
        1. Explicit ``db_path`` argument.
        2. ``PROGRESS_REPORTS_DB_PATH`` environment variable.
        3. Module-local ``modules/progress_reports/progress_reports.db``.
    """
    if db_path is not None:
        return Path(db_path)
    env_path = os.environ.get(DB_ENV_VAR)
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_connection(db_path: DbPathLike = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with Row factory and foreign keys."""
    resolved = get_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: DbPathLike = None) -> Iterator[sqlite3.Connection]:
    """Provide a transactional SQLite connection context manager."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: DbPathLike = None) -> Path:
    """Create module tables and indexes if they do not already exist."""
    resolved = get_db_path(db_path)
    with db_session(resolved) as conn:
        conn.executescript(SCHEMA_SQL)
    return resolved
