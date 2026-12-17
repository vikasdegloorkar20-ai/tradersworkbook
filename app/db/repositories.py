"""Parameterized SQLite data-access queries."""

from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any, Iterable, Sequence


# --- Users ---

def count_users(conn: sqlite3.Connection, role: str | None = None) -> int:
    if role:
        row = conn.execute("SELECT COUNT(*) FROM users WHERE role=? AND is_active=1", (role,)).fetchone()
    else:
        row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
    return int(row[0])


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT id, username, display_name, role, password_hash, is_active, created_at FROM users WHERE id=?",
        (user_id,),
    ).fetchone()


def get_user_by_username(conn: sqlite3.Connection, username: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT id, username, display_name, role, password_hash, is_active, created_at FROM users WHERE username=?",
        (username.strip(),),
    ).fetchone()


def list_users(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, username, display_name, role, is_active, created_at FROM users ORDER BY role, username"
    ).fetchall()


def create_user(
    conn: sqlite3.Connection,
    username: str,
    display_name: str,
    role: str,
    password_hash: str,
) -> int:
    now = dt.datetime.now().isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO users (username, display_name, role, password_hash, is_active, created_at) "
        "VALUES (?, ?, ?, ?, 1, ?)",
        (username.strip(), display_name.strip(), role, password_hash, now),
    )
    return int(cur.lastrowid)


def update_user_password(conn: sqlite3.Connection, user_id: int, password_hash: str) -> bool:
    cur = conn.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash, user_id))
    return cur.rowcount > 0


def set_user_active(conn: sqlite3.Connection, user_id: int, is_active: bool) -> bool:
    cur = conn.execute("UPDATE users SET is_active=? WHERE id=?", (1 if is_active else 0, user_id))
    return cur.rowcount > 0


# --- Submissions & Files ---

def count_today_by_employee(conn: sqlite3.Connection, work_date_iso: str) -> dict[str, int]:
    rows = conn.execute(
        "SELECT employee, COUNT(*) AS n FROM submissions WHERE work_date=? GROUP BY employee",
        (work_date_iso,),
    ).fetchall()
    return {r["employee"]: int(r["n"]) for r in rows}


def count_submissions_since(conn: sqlite3.Connection, start_date_iso: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM submissions WHERE work_date >= ?",
        (start_date_iso,),
    ).fetchone()
    return int(row[0])


def list_pending_decisions(
    conn: sqlite3.Connection,
    employee_filter: str | None = None,
    limit: int = 10,
) -> list[sqlite3.Row]:
    sql = (
        "SELECT * FROM submissions "
        "WHERE status='Waiting for CEO Approval' AND review_status='Pending review'"
    )
    args: list[Any] = []
    if employee_filter:
        sql += " AND employee=?"
        args.append(employee_filter)
    sql += " ORDER BY work_date DESC, id DESC LIMIT ?"
    args.append(limit)
    return conn.execute(sql, args).fetchall()


def list_recent_submissions(
    conn: sqlite3.Connection,
    employee_filter: str | None = None,
    limit: int = 10,
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM submissions"
    args: list[Any] = []
    if employee_filter:
        sql += " WHERE employee=?"
        args.append(employee_filter)
    sql += " ORDER BY work_date DESC, id DESC LIMIT ?"
    args.append(limit)
    return conn.execute(sql, args).fetchall()


def list_submissions_filtered(
    conn: sqlite3.Connection,
    *,
    employee: str = "",
    task_id: str = "",
    status: str = "",
    review_status: str = "",
    forced_employee: str | None = None,
    limit: int = 300,
) -> list[sqlite3.Row]:
    conditions = ["1=1"]
    args: list[Any] = []

    effective_employee = forced_employee if forced_employee is not None else employee
    if effective_employee:
        conditions.append("employee=?")
        args.append(effective_employee)
    if task_id:
        conditions.append("task_id=?")
        args.append(task_id)
    if status:
        conditions.append("status=?")
        args.append(status)
    if review_status:
        conditions.append("review_status=?")
        args.append(review_status)

    args.append(limit)
    sql = (
        f"SELECT * FROM submissions WHERE {' AND '.join(conditions)} "
        "ORDER BY work_date DESC, id DESC LIMIT ?"
    )
    return conn.execute(sql, args).fetchall()


def get_submission(conn: sqlite3.Connection, sub_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM submissions WHERE id=?", (sub_id,)).fetchone()


def create_submission(
    conn: sqlite3.Connection,
    *,
    work_date: str,
    employee: str,
    task_id: str,
    summary: str,
    status: str,
    blockers: str = "",
    next_step: str = "",
    import_key: str | None = None,
) -> int:
    created_at = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = conn.execute(
        "INSERT INTO submissions "
        "(created_at, work_date, employee, task_id, summary, status, blockers, next_step, import_key) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            created_at,
            work_date,
            employee,
            task_id,
            summary[:4000],
            status,
            blockers[:2000],
            next_step[:2000],
            import_key,
        ),
    )
    return int(cur.lastrowid)


def update_review(
    conn: sqlite3.Connection,
    sub_id: int,
    review_status: str,
    review_note: str,
) -> bool:
    cur = conn.execute(
        "UPDATE submissions SET review_status=?, review_note=? WHERE id=?",
        (review_status, review_note[:2000], sub_id),
    )
    return cur.rowcount > 0


def submission_exists_by_import_key(conn: sqlite3.Connection, import_key: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM submissions WHERE import_key=?",
        (import_key,),
    ).fetchone()
    return row is not None


def insert_file_record(
    conn: sqlite3.Connection,
    submission_id: int,
    original_name: str,
    stored_path: str,
    size: int,
) -> int:
    cur = conn.execute(
        "INSERT INTO files (submission_id, original_name, stored_path, size) VALUES (?, ?, ?, ?)",
        (submission_id, original_name, stored_path, size),
    )
    return int(cur.lastrowid)


def list_files_for_submission(conn: sqlite3.Connection, sub_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM files WHERE submission_id=? ORDER BY id",
        (sub_id,),
    ).fetchall()


def get_file_with_submission(conn: sqlite3.Connection, file_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT f.*, s.employee AS submission_employee "
        "FROM files f JOIN submissions s ON s.id = f.submission_id "
        "WHERE f.id=?",
        (file_id,),
    ).fetchone()


def file_counts_by_submission(conn: sqlite3.Connection) -> dict[int, int]:
    rows = conn.execute("SELECT submission_id, COUNT(*) AS n FROM files GROUP BY submission_id").fetchall()
    return {int(r["submission_id"]): int(r["n"]) for r in rows}


def all_file_names_by_submission(conn: sqlite3.Connection) -> dict[int, list[str]]:
    names: dict[int, list[str]] = {}
    for row in conn.execute("SELECT submission_id, original_name FROM files ORDER BY id"):
        names.setdefault(int(row["submission_id"]), []).append(row["original_name"])
    return names


def list_all_for_export(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM submissions ORDER BY work_date, id").fetchall()


def latest_task_statuses(
    conn: sqlite3.Connection,
    tasks: Sequence[dict[str, str]],
) -> dict[str, tuple[str, str]]:
    """Return latest status per task using SQL window function over indexed columns."""
    result: dict[str, tuple[str, str]] = {
        t["id"]: (t.get("status") or "Not Started", "") for t in tasks
    }
    rows = conn.execute(
        """
        SELECT task_id, status, work_date, review_status
        FROM (
            SELECT task_id, status, work_date, review_status,
                   ROW_NUMBER() OVER (PARTITION BY task_id ORDER BY work_date DESC, id DESC) AS rn
            FROM submissions
        )
        WHERE rn = 1
        """
    ).fetchall()
    for r in rows:
        status = r["status"]
        if status == "Waiting for CEO Approval" and r["review_status"] == "Approved":
            status = "Completed"
        result[r["task_id"]] = (status, r["work_date"])
    return result


# --- Engine Queries ---

def get_engine_state(conn: sqlite3.Connection) -> dict[str, str]:
    rows = conn.execute("SELECT key, value FROM engine_state").fetchall()
    return {r["key"]: r["value"] for r in rows}


def set_engine_state(conn: sqlite3.Connection, status: str, now_iso: str) -> None:
    for key, value in (("heartbeat", now_iso), ("status", status)):
        conn.execute(
            "INSERT INTO engine_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
