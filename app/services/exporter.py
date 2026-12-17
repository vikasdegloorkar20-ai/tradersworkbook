"""Formula-safe CSV export for submissions."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from app.db.connection import db_connection
from app.db.repositories import all_file_names_by_submission, list_all_for_export

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula injection characters in CSV output."""
    text = "" if value is None else str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def export_submissions_csv(db_path: Path) -> bytes:
    """Export all submissions and file names as UTF-8 BOM CSV bytes."""
    with db_connection(db_path) as conn:
        items = list_all_for_export(conn)
        names = all_file_names_by_submission(conn)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "Date",
            "Employee",
            "Task ID",
            "Work done today",
            "Status after today's work",
            "Blockers or help needed",
            "Next step",
            "Files",
            "CEO review",
            "CEO review note",
        ]
    )
    for row in items:
        file_list = "; ".join(names.get(int(row["id"]), []))
        writer.writerow(
            [
                sanitize_csv_cell(row["work_date"]),
                sanitize_csv_cell(row["employee"]),
                sanitize_csv_cell(row["task_id"]),
                sanitize_csv_cell(row["summary"]),
                sanitize_csv_cell(row["status"]),
                sanitize_csv_cell(row["blockers"]),
                sanitize_csv_cell(row["next_step"]),
                sanitize_csv_cell(file_list),
                sanitize_csv_cell(row["review_status"]),
                sanitize_csv_cell(row["review_note"]),
            ]
        )
    return ("\ufeff" + out.getvalue()).encode("utf-8")
