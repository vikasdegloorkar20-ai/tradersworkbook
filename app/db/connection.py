"""SQLite connection management with WAL mode and safe cleanup."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def connect(db_path: Path | str) -> sqlite3.Connection:
    """Open a configured SQLite connection with foreign keys and busy timeout."""
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


@contextmanager
def db_connection(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    """Yield a read/query SQLite connection and guarantee closure."""
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def db_transaction(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection inside a transaction; commit on success or rollback."""
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
