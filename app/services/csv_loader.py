"""Load team and task reference CSV files safely."""

from __future__ import annotations

import csv
import shutil
from dataclasses import dataclass
from pathlib import Path

SEED_CSV_FILES = ("team.csv", "tasks.csv")


def seed_portal_data(data_dir: Path, source_dir: Path) -> list[str]:
    """Copy bundled reference CSVs into data_dir when missing (e.g. fresh persistent disk)."""
    data_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    dest_root = data_dir.resolve()
    src_root = source_dir.resolve()
    if dest_root == src_root:
        return copied

    for name in SEED_CSV_FILES:
        src = src_root / name
        dst = dest_root / name
        if not dst.exists() and src.is_file():
            shutil.copy2(src, dst)
            copied.append(name)
    return copied


@dataclass(frozen=True)
class PortalData:
    team: list[dict[str, str]]
    tasks: list[dict[str, str]]
    team_by_name: dict[str, dict[str, str]]
    task_by_id: dict[str, dict[str, str]]


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def load_portal_data(data_dir: Path) -> PortalData:
    team = _read_csv(data_dir / "team.csv")
    tasks = _read_csv(data_dir / "tasks.csv")
    return PortalData(
        team=team,
        tasks=tasks,
        team_by_name={p["name"]: p for p in team if p.get("name")},
        task_by_id={t["id"]: t for t in tasks if t.get("id")},
    )
