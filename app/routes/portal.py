"""Core portal routes: Today, Submit work, All work, Submission detail, CEO review, Tasks."""

from __future__ import annotations

import datetime as dt
import json

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from app.config import REVIEWS, STATUSES, TEXT_TYPES
from app.db.connection import db_connection, db_transaction
from app.db.repositories import (
    count_submissions_since,
    count_today_by_employee,
    create_submission,
    file_counts_by_submission,
    get_submission,
    latest_task_statuses,
    list_files_for_submission,
    list_pending_decisions,
    list_recent_submissions,
    list_submissions_filtered,
    update_review,
)
from app.security.auth import admin_required, can_access_submission, login_required
from app.security.files import is_allowed_extension, resolve_safe_upload_path, store_filestorage
from app.services.engine_status import engine_info
from app.services.formatting import long_date
from app.services.markdown import md_to_html

portal_bp = Blueprint("portal", __name__)


def _parse_optional_int(raw: str | None) -> int | None:
    if raw is None or not raw.strip():
        return None
    try:
        val = int(raw)
        return val if val >= 0 else None
    except ValueError:
        return None


def _member_filter_for_user(user: dict, config) -> str | None:
    if user["role"] == "admin" or config.members_see_all_work:
        return None
    return user["display_name"]


@portal_bp.route("/", methods=["GET"])
@login_required
def home():
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    user = g.current_user
    emp_scope = _member_filter_for_user(user, config)

    t = dt.date.today()
    iso = t.isoformat()
    week_start = (t - dt.timedelta(days=t.weekday())).isoformat()

    with db_connection(config.db_path) as conn:
        per_person = count_today_by_employee(conn, iso)
        week_total = count_submissions_since(conn, week_start)
        decisions = list_pending_decisions(conn, employee_filter=emp_scope, limit=10)
        recent = list_recent_submissions(conn, employee_filter=emp_scope, limit=10)
        task_statuses = latest_task_statuses(conn, portal_data.tasks)

    completed_tasks = sum(1 for st, _ in task_statuses.values() if st == "Completed")
    total_tasks = len(portal_data.tasks)

    holiday = t.weekday() >= 5
    uploaded = sum(1 for p in portal_data.team if per_person.get(p["name"], 0) > 0)
    eng_text, eng_paused, eng_known = engine_info(config.db_path, config.stop_file)

    imp_added = _parse_optional_int(request.args.get("imported"))
    imp_skipped = _parse_optional_int(request.args.get("skipped")) or 0
    notice = None
    if imp_added is not None:
        notice = (
            f"Loaded {imp_added} new entr{'y' if imp_added == 1 else 'ies'} "
            f"from the work pack. {imp_skipped} already in the portal."
        )

    return render_template(
        "home.html",
        today_label=long_date(t),
        holiday=holiday,
        uploaded=uploaded,
        team=portal_data.team,
        per_person=per_person,
        week_total=week_total,
        decisions=decisions,
        recent=recent,
        task_by_id=portal_data.task_by_id,
        completed_tasks=completed_tasks,
        total_tasks=total_tasks,
        eng_text=eng_text,
        eng_paused=eng_paused,
        eng_known=eng_known,
        has_pack=(config.import_dir / "manifest.csv").is_file(),
        notice=notice,
    )


@portal_bp.route("/submit", methods=["GET", "POST"])
@login_required
def submit():
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    user = g.current_user
    today_date = dt.date.today()

    tasks_json = json.dumps(
        [{"id": t["id"], "name": t["name"], "owner": t["owner"]} for t in portal_data.tasks]
    )

    # Members default to their own name if present in team.csv
    locked_employee = None
    if user["role"] != "admin" and user["display_name"] in portal_data.team_by_name:
        locked_employee = user["display_name"]

    if request.method == "GET":
        values = {
            "employee": locked_employee or request.args.get("employee", ""),
            "task_id": request.args.get("task_id", ""),
            "status": request.args.get("status", "In Progress"),
            "work_date": request.args.get("work_date") or today_date.isoformat(),
            "summary": "",
            "blockers": "",
            "next_step": "",
        }
        return render_template(
            "submit.html",
            values=values,
            error=None,
            team=portal_data.team,
            statuses=STATUSES,
            max_mb=config.max_mb,
            today_iso=today_date.isoformat(),
            tasks_json=tasks_json,
            locked_employee=locked_employee,
        )

    employee = locked_employee or (request.form.get("employee") or "").strip()
    task_id = (request.form.get("task_id") or "").strip()
    status = (request.form.get("status") or "").strip()
    summary = (request.form.get("summary") or "").strip()
    blockers = (request.form.get("blockers") or "").strip()
    next_step = (request.form.get("next_step") or "").strip()
    work_date_raw = (request.form.get("work_date") or "").strip()

    try:
        day = dt.date.fromisoformat(work_date_raw)
    except ValueError:
        day = None

    uploaded_files = [
        f for f in request.files.getlist("files") if f and f.filename and f.filename.strip()
    ]

    error = None
    if employee not in portal_data.team_by_name:
        error = "Choose who the work is from."
    elif task_id not in portal_data.task_by_id:
        error = "Choose a task from the list."
    elif status not in STATUSES:
        error = "Choose a status."
    elif not summary:
        error = "Describe what was done."
    elif day is None:
        error = "Enter a valid work date."
    elif day > today_date:
        error = "The work date cannot be in the future."
    elif day.weekday() >= 5 and not config.allow_weekends:
        error = "Saturday and Sunday are holidays. Pick a Monday to Friday date."
    else:
        for storage in uploaded_files:
            if not is_allowed_extension(storage.filename or "", config.allowed_extensions):
                allowed_list = ", ".join(sorted(config.allowed_extensions))
                error = f"Unsupported file type for '{storage.filename}'. Allowed: {allowed_list}"
                break

    if not error and uploaded_files:
        total_size = 0
        for storage in uploaded_files:
            storage.stream.seek(0, 2)
            total_size += storage.stream.tell()
            storage.stream.seek(0)
        if total_size > config.max_bytes:
            error = f"The files add up to more than {config.max_mb} MB. Remove some and try again."

    if error:
        values = {
            "employee": employee,
            "task_id": task_id,
            "status": status,
            "work_date": work_date_raw or today_date.isoformat(),
            "summary": summary,
            "blockers": blockers,
            "next_step": next_step,
        }
        return (
            render_template(
                "submit.html",
                values=values,
                error=error,
                team=portal_data.team,
                statuses=STATUSES,
                max_mb=config.max_mb,
                today_iso=today_date.isoformat(),
                tasks_json=tasks_json,
                locked_employee=locked_employee,
            ),
            400,
        )

    with db_transaction(config.db_path) as conn:
        sub_id = create_submission(
            conn,
            work_date=day.isoformat(),
            employee=employee,
            task_id=task_id,
            summary=summary,
            status=status,
            blockers=blockers,
            next_step=next_step,
        )
        for storage in uploaded_files:
            store_filestorage(
                conn,
                config.upload_dir,
                sub_id,
                task_id,
                day,
                employee,
                storage,
            )

    return redirect(url_for("portal.detail", sub_id=sub_id, saved=1))


@portal_bp.route("/work", methods=["GET"])
@login_required
def work_list():
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    user = g.current_user

    employee = (request.args.get("employee") or "").strip()
    task_id = (request.args.get("task") or "").strip()
    status = (request.args.get("status") or "").strip()
    review = (request.args.get("review") or "").strip()
    forced_employee = _member_filter_for_user(user, config)

    with db_connection(config.db_path) as conn:
        items = list_submissions_filtered(
            conn,
            employee=employee,
            task_id=task_id,
            status=status,
            review_status=review,
            forced_employee=forced_employee,
            limit=300,
        )
        counts = file_counts_by_submission(conn)

    return render_template(
        "work.html",
        items=items,
        counts=counts,
        task_by_id=portal_data.task_by_id,
        team=portal_data.team,
        statuses=STATUSES,
        reviews=REVIEWS,
        filters={
            "employee": forced_employee or employee,
            "task": task_id,
            "status": status,
            "review": review,
        },
        forced_employee=forced_employee,
    )


@portal_bp.route("/work/<int:sub_id>", methods=["GET"])
@login_required
def detail(sub_id: int):
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    user = g.current_user

    with db_connection(config.db_path) as conn:
        row = get_submission(conn, sub_id)
        if row is None:
            abort(404)
        if not can_access_submission(user, row["employee"], config):
            abort(403)
        files = list_files_for_submission(conn, sub_id)

    previews = []
    for f in files:
        ext = "." + f["original_name"].rsplit(".", 1)[-1].lower() if "." in f["original_name"] else ""
        if ext in TEXT_TYPES and int(f["size"]) <= 400_000:
            full = resolve_safe_upload_path(config.upload_dir, f["stored_path"])
            if full is not None and full.is_file():
                text = full.read_bytes().decode("utf-8", "replace")
                previews.append(
                    {
                        "name": f["original_name"],
                        "is_markdown": ext == ".md",
                        "html": md_to_html(text) if ext == ".md" else None,
                        "raw": None if ext == ".md" else text,
                    }
                )

    task = portal_data.task_by_id.get(row["task_id"], {"name": "", "deadline": ""})
    person = portal_data.team_by_name.get(row["employee"], {"position": ""})

    return render_template(
        "detail.html",
        row=row,
        task=task,
        person=person,
        files=files,
        previews=previews,
        reviews=REVIEWS,
        saved="saved" in request.args,
    )


@portal_bp.route("/work/<int:sub_id>/review", methods=["POST"])
@admin_required
def save_review(sub_id: int):
    config = current_app.extensions["tw_config"]
    review_status = (request.form.get("review_status") or "").strip()
    review_note = request.form.get("review_note") or ""

    if review_status not in REVIEWS:
        return (
            render_template(
                "error.html",
                title="Choose a decision",
                heading="Choose a decision",
                message="Go back and pick Approved, Changes requested, or Pending review.",
            ),
            400,
        )

    with db_transaction(config.db_path) as conn:
        updated = update_review(conn, sub_id, review_status, review_note)
    if not updated:
        abort(404)

    return redirect(url_for("portal.detail", sub_id=sub_id))


@portal_bp.route("/tasks", methods=["GET"])
@login_required
def tasks():
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    employee = (request.args.get("employee") or "").strip()
    status_f = (request.args.get("status") or "").strip()

    with db_connection(config.db_path) as conn:
        current = latest_task_statuses(conn, portal_data.tasks)

    rows = []
    for t in portal_data.tasks:
        st, _ = current.get(t["id"], ("Not Started", ""))
        if employee and t["owner"] != employee:
            continue
        if status_f and st != status_f:
            continue
        rows.append({**t, "current_status": st})

    return render_template(
        "tasks.html",
        rows=rows,
        team=portal_data.team,
        statuses=STATUSES,
        filters={"employee": employee, "status": status_f},
    )
