"""Idempotent SQLite schema creation, safe migrations, and indexes."""

from __future__ import annotations

from pathlib import Path

from .connection import db_transaction

BASE_SCHEMA = """
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    work_date TEXT NOT NULL,
    employee TEXT NOT NULL,
    task_id TEXT NOT NULL,
    summary TEXT NOT NULL,
    status TEXT NOT NULL,
    blockers TEXT NOT NULL DEFAULT '',
    next_step TEXT NOT NULL DEFAULT '',
    review_status TEXT NOT NULL DEFAULT 'Pending review',
    review_note TEXT NOT NULL DEFAULT '',
    import_key TEXT
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL REFERENCES submissions(id) ON DELETE CASCADE,
    original_name TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    size INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'member')),
    password_hash TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS engine_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    run_date TEXT NOT NULL,
    task_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    source_submission_id INTEGER,
    submission_id INTEGER,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    model TEXT,
    ok INTEGER NOT NULL DEFAULT 1,
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS engine_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

INDEXES_SQL = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_import_key
    ON submissions(import_key) WHERE import_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_submissions_work_date_id
    ON submissions(work_date DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_task_work
    ON submissions(task_id, work_date, id);
CREATE INDEX IF NOT EXISTS idx_submissions_employee
    ON submissions(employee);
CREATE INDEX IF NOT EXISTS idx_submissions_status_review
    ON submissions(status, review_status);
CREATE INDEX IF NOT EXISTS idx_files_submission_id
    ON files(submission_id);
CREATE INDEX IF NOT EXISTS idx_engine_runs_date_kind_ok
    ON engine_runs(run_date, kind, ok);
CREATE INDEX IF NOT EXISTS idx_engine_runs_source
    ON engine_runs(kind, source_submission_id);
"""


def init_db(db_path: Path, data_dir: Path, upload_dir: Path) -> None:
    """Create storage directories, initialize tables/indexes, and enable WAL mode."""
    data_dir.mkdir(parents=True, exist_ok=True)
    upload_dir.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with db_transaction(db_path) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.executescript(BASE_SCHEMA)

        # Preserve compatibility with v1.0 databases lacking import_key
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(submissions)")}
        if "import_key" not in columns:
            conn.execute("ALTER TABLE submissions ADD COLUMN import_key TEXT")

        conn.executescript(INDEXES_SQL)
