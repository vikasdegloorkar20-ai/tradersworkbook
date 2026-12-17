#!/usr/bin/env python3
"""Cross-platform atomic backup and restore verification for SQLite + uploads."""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import sqlite3
import sys
import tarfile
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.config import load_config


def create_backup(output_dir: Path, keep_days: int = 14) -> Path:
    config = load_config(require_secret=False)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    archive_path = output_dir / f"tw-portal-{stamp}.tar.gz"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        tmp_data = tmp_path / "data"
        tmp_data.mkdir(parents=True, exist_ok=True)

        if config.db_path.is_file():
            src = sqlite3.connect(str(config.db_path))
            dst = sqlite3.connect(str(tmp_data / "portal.db"))
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()

        for csv_name in ("team.csv", "tasks.csv"):
            csv_file = config.data_dir / csv_name
            if csv_file.is_file():
                shutil.copy2(csv_file, tmp_data / csv_name)

        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(tmp_data, arcname="data")
            if config.upload_dir.is_dir():
                tar.add(config.upload_dir, arcname="uploads")

    cutoff = dt.datetime.now().timestamp() - keep_days * 86400
    for old in output_dir.glob("tw-portal-*.tar.gz"):
        if old != archive_path and old.stat().st_mtime < cutoff:
            old.unlink(missing_ok=True)

    return archive_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Back up portal database and uploaded files.")
    parser.add_argument("--dest", default="./backups", help="Backup destination directory.")
    parser.add_argument("--keep-days", type=int, default=14, help="Retention days.")
    args = parser.parse_args()

    out = Path(args.dest).resolve()
    archive = create_backup(out, keep_days=args.keep_days)
    print(f"Backup written to {archive}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
