"""Trader's Workbook team engine (background AI draft/revision worker).

Runs on working days, drafts work for tasks marked auto=yes in data/tasks.csv,
and revises drafts when the CEO requests changes with a review note.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from app.config import AppConfig, load_config
from app.db.connection import db_connection, db_transaction
from app.db.repositories import (
    create_submission,
    latest_task_statuses,
    set_engine_state,
)
from app.db.schema import init_db
from app.security.files import resolve_safe_upload_path, slugify, store_bytes
from app.services.csv_loader import PortalData, load_portal_data, seed_portal_data

logger = logging.getLogger("tw.engine")

PRIORITY_RANK = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}

RULES = (
    "Follow the hard rules in the company context. You write drafts only. "
    "You cannot browse the web, see the live app, or contact anyone. "
    "Do not invent facts or numbers. Label assumptions. List open questions for the CEO."
)

SKILL_NOTE = (
    "You cannot run live tools such as Lighthouse, axe or Chrome DevTools, and you cannot open the app. "
    "Where a skill calls for a live audit, write it as a step for a person to run. "
    "Mark each finding as [Seen in screenshot] or [Needs live audit]."
)


class FatalApiError(RuntimeError):
    """The API refused the key. Retrying will not help."""


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def role_text(context_dir: Path, name: str) -> str:
    text = _read_text(context_dir / "roles.md")
    for block in re.split(r"(?m)^## ", text):
        if block.startswith(name):
            return block.split("\n", 1)[1].strip() if "\n" in block else ""
    return ""


def skills_text(context_dir: Path, name: str) -> str:
    folder = context_dir / "skills" / slugify(name)
    if not folder.is_dir():
        return ""
    parts = [_read_text(p) for p in sorted(folder.iterdir()) if p.suffix.lower() == ".md"]
    return "\n\n".join(x for x in parts if x.strip())


def in_work_window(config: AppConfig, now: dt.datetime) -> bool:
    return config.ignore_hours or (now.weekday() < 5 and config.work_start <= now.hour < config.work_end)


def usage_today(conn: sqlite3.Connection, day_iso: str) -> tuple[int, int]:
    runs = conn.execute(
        "SELECT COUNT(*) FROM engine_runs WHERE run_date=? AND ok=1",
        (day_iso,),
    ).fetchone()[0]
    tokens = conn.execute(
        "SELECT COALESCE(SUM(input_tokens + output_tokens), 0) FROM engine_runs WHERE run_date=?",
        (day_iso,),
    ).fetchone()[0]
    return int(runs), int(tokens)


def eligible_tasks(
    conn: sqlite3.Connection,
    portal_data: PortalData,
    day_iso: str,
) -> list[dict[str, str]]:
    status = latest_task_statuses(conn, portal_data.tasks)
    done_today = {
        r["task_id"]
        for r in conn.execute(
            "SELECT task_id FROM engine_runs WHERE run_date=? AND kind='draft'",
            (day_iso,),
        )
    }
    found = []
    for t in portal_data.tasks:
        if (t.get("auto") or "").strip().lower() != "yes":
            continue
        if status.get(t["id"], ("Not Started", ""))[0] not in ("Not Started", "In Progress"):
            continue
        if t["id"] in done_today:
            continue
        found.append(t)
    found.sort(key=lambda t: (t["deadline"], PRIORITY_RANK.get(t["priority"], 9), t["id"]))
    return found


def revisions_needed(conn: sqlite3.Connection, portal_data: PortalData) -> list[sqlite3.Row]:
    rows = conn.execute(
        "SELECT * FROM submissions WHERE review_status='Changes requested' "
        "AND TRIM(review_note) != '' ORDER BY id"
    ).fetchall()
    out = []
    for r in rows:
        done = conn.execute(
            "SELECT 1 FROM engine_runs WHERE kind='revision' AND source_submission_id=?",
            (r["id"],),
        ).fetchone()
        if not done and r["task_id"] in portal_data.task_by_id:
            out.append(r)
    return out


def team_progress(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        "SELECT task_id, employee, summary FROM submissions WHERE review_status='Approved' "
        "ORDER BY id DESC LIMIT 8"
    ).fetchall()
    if not rows:
        return "No approved work yet."
    return "\n".join(f"- {r['task_id']} ({r['employee']}): {r['summary'][:160]}" for r in rows)


def previous_draft(conn: sqlite3.Connection, upload_dir: Path, submission_id: int) -> str:
    for f in conn.execute("SELECT * FROM files WHERE submission_id=? ORDER BY id", (submission_id,)):
        if f["original_name"].lower().endswith((".md", ".txt")):
            full = resolve_safe_upload_path(upload_dir, f["stored_path"])
            if full is not None and full.is_file():
                return _read_text(full)[:12000]
    return ""


def build_prompts(
    conn: sqlite3.Connection,
    config: AppConfig,
    portal_data: PortalData,
    task: dict[str, str],
    revision: sqlite3.Row | None = None,
) -> tuple[str, str]:
    person = portal_data.team_by_name[task["owner"]]
    company = _read_text(config.context_dir / "company.md")
    skills = skills_text(config.context_dir, person["name"])
    skills_block = f"\n\n## Skills you must follow\n{SKILL_NOTE}\n\n{skills}" if skills else ""
    system = (
        f"You are {person['name']}, {person['position']} at Trader's Workbook.\n\n"
        f"{company}\n\n## Your role\n{role_text(config.context_dir, person['name'])}{skills_block}\n\n{RULES}"
    )
    header = (
        f"Task {task['id']}: {task['name']}\nPriority: {task['priority']}. Deadline: {task['deadline']}.\n\n"
        f"Recent approved work by the team:\n{team_progress(conn)}\n\n"
    )
    form = (
        "Write the deliverable as a Markdown document.\n"
        "- First line: a title starting with '# '.\n"
        f"- Second line: Prepared by {person['name']} ({person['position']}) for {task['id']}. "
        "Auto draft for CEO review.\n"
        "- Short sections. Use tables only where they help.\n"
        "- Label statements as [Stated by CEO], [From the app], [Assumption] or [Needs input].\n"
        "- End with 'Open questions for the CEO' (at most 5).\n"
        "- Keep it under about 900 words unless the task needs more.\n"
    )
    if revision is None:
        return system, header + form
    old = previous_draft(conn, config.upload_dir, int(revision["id"])) or revision["summary"]
    user = (
        header
        + "The CEO asked for changes to the earlier draft.\n\n"
        + f"CEO note:\n{revision['review_note']}\n\nEarlier draft:\n{old}\n\n"
        + "Write the full revised document. Apply the CEO's note exactly. Keep what was not criticised.\n"
        + form
    )
    return system, user


def call_claude(config: AppConfig, system: str, user: str) -> tuple[str, int, int]:
    body = json.dumps(
        {
            "model": config.model,
            "max_tokens": config.max_output_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
    ).encode("utf-8")
    headers = {
        "content-type": "application/json",
        "x-api-key": config.anthropic_api_key,
        "anthropic-version": "2023-06-01",
    }
    delay = 5
    for attempt in range(4):
        req = urllib.request.Request(config.api_url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            usage = data.get("usage", {})
            return text.strip(), int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            if exc.code in (401, 403):
                raise FatalApiError(f"API credentials rejected ({exc.code}). Verify ANTHROPIC_API_KEY.") from exc
            if exc.code in (429, 500, 502, 503, 529) and attempt < 3:
                time.sleep(delay)
                delay *= 3
                continue
            raise RuntimeError(f"API error {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            if attempt < 3:
                time.sleep(delay)
                delay *= 3
                continue
            raise RuntimeError(f"Network error: {exc.reason}") from exc
    raise RuntimeError("The API did not answer.")


def save_work(
    conn: sqlite3.Connection,
    config: AppConfig,
    task: dict[str, str],
    text: str,
    kind: str,
    source_id: int | None,
    in_tok: int,
    out_tok: int,
) -> int:
    day = dt.date.today()
    label = "Revised after CEO feedback" if kind == "revision" else "Auto draft"
    summary = (
        f"[{label}] {task['name']}. Written by the team engine from the company context. "
        "Check every fact before use."
    )
    key = f"engine-{task['id']}-{day.isoformat()}-{int(time.time())}"
    sub_id = create_submission(
        conn,
        work_date=day.isoformat(),
        employee=task["owner"],
        task_id=task["id"],
        summary=summary,
        status="Waiting for CEO Approval",
        blockers="Written by an AI worker with no access to the live app, code or database. Facts are labelled.",
        next_step="Approve it, or request changes with a note.",
        import_key=key,
    )
    name = f"{task['id']}-{slugify(task['name'])[:40]}-{'revised' if kind == 'revision' else 'draft'}.md"
    store_bytes(
        conn,
        config.upload_dir,
        sub_id,
        task["id"],
        day,
        task["owner"],
        name,
        (text + "\n").encode("utf-8"),
    )
    conn.execute(
        "INSERT INTO engine_runs (created_at, run_date, task_id, kind, source_submission_id, submission_id, "
        "input_tokens, output_tokens, model, ok) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
        (
            dt.datetime.now().isoformat(timespec="seconds"),
            day.isoformat(),
            task["id"],
            kind,
            source_id,
            sub_id,
            in_tok,
            out_tok,
            config.model,
        ),
    )
    return sub_id


def record_failure(
    conn: sqlite3.Connection,
    config: AppConfig,
    task: dict[str, str],
    kind: str,
    source_id: int | None,
    note: str,
) -> None:
    conn.execute(
        "INSERT INTO engine_runs (created_at, run_date, task_id, kind, source_submission_id, model, ok, note) "
        "VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
        (
            dt.datetime.now().isoformat(timespec="seconds"),
            dt.date.today().isoformat(),
            task["id"],
            kind,
            source_id,
            config.model,
            note[:300],
        ),
    )


def _update_state(db_path: Path, status: str) -> None:
    with db_transaction(db_path) as conn:
        set_engine_state(conn, status, dt.datetime.now().isoformat(timespec="seconds"))


def run_cycle(config: AppConfig, portal_data: PortalData, dry: bool = False) -> list[dict[str, Any]]:
    """Run one scheduling cycle. Returns list of planned/executed task actions."""
    day_iso = dt.date.today().isoformat()
    with db_connection(config.db_path) as conn:
        runs, tokens = usage_today(conn, day_iso)
        if runs >= config.max_tasks_per_day:
            _update_state(config.db_path, "Daily task limit reached")
            logger.info("Daily task limit reached (%d).", runs)
            return []
        if tokens >= config.daily_token_cap:
            _update_state(config.db_path, "Daily token limit reached")
            logger.info("Daily token limit reached (%d).", tokens)
            return []

        work: list[tuple[str, dict[str, str], sqlite3.Row | None]] = []
        for r in revisions_needed(conn, portal_data):
            work.append(("revision", portal_data.task_by_id[r["task_id"]], r))
        for t in eligible_tasks(conn, portal_data, day_iso):
            work.append(("draft", t, None))
        work = work[: max(0, min(config.max_per_cycle, config.max_tasks_per_day - runs))]

    if not work:
        _update_state(config.db_path, "Waiting for work")
        logger.info("Nothing to do.")
        return []

    actions: list[dict[str, Any]] = []
    failures = 0
    for kind, task, source in work:
        with db_connection(config.db_path) as conn:
            system, user = build_prompts(conn, config, portal_data, task, source)
        if dry:
            logger.info(
                "DRY RUN: would %s %s for %s (prompt %d chars)",
                kind,
                task["id"],
                task["owner"],
                len(system) + len(user),
            )
            actions.append({"kind": kind, "task_id": task["id"], "owner": task["owner"], "dry": True})
            continue

        _update_state(config.db_path, f"Working on {task['id']}")
        logger.info("Working on %s (%s) for %s...", task["id"], kind, task["owner"])
        try:
            text, in_tok, out_tok = call_claude(config, system, user)
            if not text:
                raise RuntimeError("The model returned no text.")
            with db_transaction(config.db_path) as conn:
                sub_id = save_work(
                    conn,
                    config,
                    task,
                    text,
                    kind,
                    int(source["id"]) if source else None,
                    in_tok,
                    out_tok,
                )
            logger.info("Saved entry %d for %s (%d tokens).", sub_id, task["id"], in_tok + out_tok)
            actions.append({"kind": kind, "task_id": task["id"], "submission_id": sub_id})
            failures = 0
        except FatalApiError:
            raise
        except Exception as exc:
            logger.error("Failed on %s: %s", task["id"], exc)
            with db_transaction(config.db_path) as conn:
                record_failure(
                    conn,
                    config,
                    task,
                    kind,
                    int(source["id"]) if source else None,
                    str(exc),
                )
            failures += 1
            if failures >= 2:
                logger.warning("Two failures in a row. Stopping this cycle.")
                break

        with db_connection(config.db_path) as conn:
            _, tokens = usage_today(conn, day_iso)
        if tokens >= config.daily_token_cap:
            logger.info("Daily token limit reached. Stopping for today.")
            break

    _update_state(config.db_path, "Waiting for work")
    return actions


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = argv if argv is not None else sys.argv[1:]
    dry = "--dry-run" in args
    once = "--once" in args or dry

    config = load_config(require_secret=False)
    init_db(config.db_path, config.data_dir, config.upload_dir)
    seed_portal_data(config.data_dir, config.base_dir / "data")
    portal_data = load_portal_data(config.data_dir)

    if not dry and not config.anthropic_api_key:
        print("No API key found. Set ANTHROPIC_API_KEY in .env or environment first.")
        return 1

    logger.info(
        "Trader's Workbook team engine starting (model=%s hours=%02d:00-%02d:00 limits=%d/%d)",
        config.model,
        config.work_start,
        config.work_end,
        config.max_tasks_per_day,
        config.daily_token_cap,
    )

    while True:
        try:
            now = dt.datetime.now()
            if config.stop_file.exists():
                _update_state(config.db_path, "Paused")
                logger.info("Paused (STOP file present).")
            elif not in_work_window(config, now) and not dry:
                _update_state(config.db_path, "Outside working hours")
                logger.info("Outside working hours.")
            else:
                run_cycle(config, portal_data, dry=dry)
        except FatalApiError as exc:
            logger.error("%s Engine stopped.", exc)
            return 1
        except Exception as exc:
            logger.exception("Cycle error: %s", exc)

        if once:
            break
        try:
            time.sleep(config.engine_interval_min * 60)
        except KeyboardInterrupt:
            logger.info("Stopped.")
            break
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(0)
