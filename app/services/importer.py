"""Idempotent work-pack importer for import/manifest.csv."""

from __future__ import annotations

import csv
import datetime as dt
import logging
from pathlib import Path

from app.config import STATUSES
from app.db.connection import db_transaction
from app.db.repositories import create_submission, submission_exists_by_import_key
from app.security.files import store_bytes
from app.services.csv_loader import PortalData

logger = logging.getLogger(__name__)


def import_pack(
    *,
    db_path: Path,
    import_dir: Path,
    upload_dir: Path,
    portal_data: PortalData,
) -> tuple[int, int]:
    """Load work from import/manifest.csv. Safe to re-run via unique import_key."""
    manifest = import_dir / "manifest.csv"
    if not manifest.is_file():
        return 0, 0

    with manifest.open(newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))

    files_root = (import_dir / "files").resolve()
    added = 0
    skipped = 0

    with db_transaction(db_path) as conn:
        for row in rows:
            key = (row.get("key") or "").strip()
            if not key:
                continue
            if submission_exists_by_import_key(conn, key):
                skipped += 1
                continue

            employee = (row.get("employee") or "").strip()
            task_id = (row.get("task_id") or "").strip()
            status = (row.get("status") or "").strip()
            summary = (row.get("summary") or "").strip()
            try:
                day = dt.date.fromisoformat((row.get("work_date") or "").strip())
            except ValueError:
                day = None

            if (
                employee not in portal_data.team_by_name
                or task_id not in portal_data.task_by_id
                or status not in STATUSES
                or not summary
                or day is None
            ):
                logger.warning("Import skipped invalid row key=%s", key)
                skipped += 1
                continue

            sub_id = create_submission(
                conn,
                work_date=day.isoformat(),
                employee=employee,
                task_id=task_id,
                summary=summary,
                status=status,
                blockers=row.get("blockers") or "",
                next_step=row.get("next_step") or "",
                import_key=key,
            )

            for rel in [x.strip() for x in (row.get("files") or "").split(";") if x.strip()]:
                src = (files_root / rel).resolve()
                try:
                    src.relative_to(files_root)
                except ValueError:
                    logger.warning("Import blocked traversal path key=%s rel=%s", key, rel)
                    continue
                if not src.is_file():
                    logger.warning("Import missing file key=%s rel=%s", key, rel)
                    continue
                store_bytes(
                    conn,
                    upload_dir,
                    sub_id,
                    task_id,
                    day,
                    employee,
                    src.name,
                    src.read_bytes(),
                )
            added += 1

    return added, skipped
