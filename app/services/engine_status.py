"""Background team engine status inspection and pause/resume toggle."""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

from app.db.connection import db_connection
from app.db.repositories import get_engine_state


def engine_info(db_path: Path, stop_file: Path) -> tuple[str, bool, bool]:
    """Return (status_text, is_paused, is_known) for the background team engine."""
    paused = stop_file.exists()
    try:
        with db_connection(db_path) as conn:
            rows = get_engine_state(conn)
    except sqlite3.Error:
        return "Not set up", paused, False

    beat = rows.get("heartbeat", "")
    if not beat:
        return "Not running", paused, False

    try:
        age = (dt.datetime.now() - dt.datetime.fromisoformat(beat)).total_seconds()
    except ValueError:
        age = 10**9

    if age > 3 * 3600:
        return f"Not running (last seen {beat[:16].replace('T', ' ')})", paused, True
    label = "Paused by you" if paused else rows.get("status", "Running")
    return f"{label}. Last check {beat[11:16]}", paused, True


def toggle_engine_pause(stop_file: Path) -> bool:
    """Toggle the STOP file. Returns True if now paused, False if resumed."""
    if stop_file.exists():
        stop_file.unlink()
        return False
    stop_file.parent.mkdir(parents=True, exist_ok=True)
    stop_file.write_text("paused", encoding="utf-8")
    return True
