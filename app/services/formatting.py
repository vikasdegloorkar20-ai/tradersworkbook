"""Date and file-size display formatters."""

from __future__ import annotations

import datetime as dt


def long_date(d: dt.date) -> str:
    return f"{d:%A} {d.day} {d:%B %Y}"


def short_date(iso: str | None) -> str:
    if not iso:
        return ""
    try:
        d = dt.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso
    return f"{d:%a} {d.day} {d:%b}"


def safe_long_date(iso: str | None) -> str:
    if not iso:
        return ""
    try:
        return long_date(dt.date.fromisoformat(iso))
    except (TypeError, ValueError):
        return iso


def human_size(size: int | float) -> str:
    n = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} GB"
