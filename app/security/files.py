"""Safe filename normalization, extension allowlisting, and traversal-proof storage."""

from __future__ import annotations

import datetime as dt
import os
import re
import sqlite3
from pathlib import Path
from typing import Iterable

from werkzeug.datastructures import FileStorage

from app.db.repositories import insert_file_record

TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def safe_filename(name: str) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base = os.path.basename((name or "").replace("\\", "/"))
    cleaned = re.sub(r"[^\w.() -]", "_", base).strip(" .")
    return (cleaned or "file")[:120]


def is_allowed_extension(filename: str, allowed_extensions: Iterable[str]) -> bool:
    """Check whether a filename has a non-empty allowlisted extension."""
    ext = Path(safe_filename(filename)).suffix.lower()
    return bool(ext) and ext in {e.lower() for e in allowed_extensions}


def resolve_safe_upload_path(upload_dir: Path, stored_path: str) -> Path | None:
    """Resolve a stored relative path and verify it strictly resides within upload_dir."""
    if not stored_path:
        return None
    root = upload_dir.resolve()
    candidate = (root / stored_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    if candidate == root:
        return None
    return candidate


def _unique_target(folder: Path, prefix: str, clean_name: str) -> Path:
    target = folder / (prefix + clean_name)
    stem = target.stem
    ext = target.suffix
    counter = 2
    while target.exists():
        target = folder / f"{stem}-{counter}{ext}"
        counter += 1
    return target


def _validated_folder(upload_dir: Path, task_id: str) -> Path:
    if not TASK_ID_PATTERN.match(task_id):
        raise ValueError(f"Invalid task_id for file storage: {task_id!r}")
    root = upload_dir.resolve()
    folder = (root / task_id).resolve()
    try:
        folder.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Unsafe upload folder for task_id {task_id!r}") from exc
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def store_bytes(
    conn: sqlite3.Connection,
    upload_dir: Path,
    sub_id: int,
    task_id: str,
    day: dt.date,
    employee: str,
    original_name: str,
    payload: bytes,
) -> str:
    """Persist raw bytes safely under upload_dir/<task_id>/ and insert DB record."""
    clean = safe_filename(original_name)
    folder = _validated_folder(upload_dir, task_id)
    prefix = f"{day.isoformat()}_{slugify(employee)}_"
    target = _unique_target(folder, prefix, clean)

    target.write_bytes(payload)
    rel = target.relative_to(upload_dir.resolve()).as_posix()
    insert_file_record(conn, sub_id, clean, rel, len(payload))
    return rel


def store_filestorage(
    conn: sqlite3.Connection,
    upload_dir: Path,
    sub_id: int,
    task_id: str,
    day: dt.date,
    employee: str,
    storage: FileStorage,
) -> str | None:
    """Stream a Werkzeug FileStorage upload to disk without buffering duplicates."""
    raw_name = storage.filename or ""
    clean = safe_filename(raw_name)
    folder = _validated_folder(upload_dir, task_id)
    prefix = f"{day.isoformat()}_{slugify(employee)}_"
    target = _unique_target(folder, prefix, clean)

    storage.stream.seek(0)
    size = 0
    with target.open("wb") as fh:
        while True:
            chunk = storage.stream.read(65536)
            if not chunk:
                break
            fh.write(chunk)
            size += len(chunk)

    if size == 0:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        return None

    rel = target.relative_to(upload_dir.resolve()).as_posix()
    insert_file_record(conn, sub_id, clean, rel, size)
    return rel
