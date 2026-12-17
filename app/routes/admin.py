"""Admin-only routes: CSV export, work-pack import, engine toggle, and user management."""

from __future__ import annotations

import logging
import re

from flask import (
    Blueprint,
    Response,
    current_app,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from app.db.connection import db_connection, db_transaction
from app.db.repositories import (
    count_users,
    create_user,
    get_user_by_id,
    get_user_by_username,
    list_users,
    set_user_active,
)
from app.security.auth import admin_required, hash_password, validate_password_strength
from app.services.engine_status import toggle_engine_pause
from app.services.exporter import export_submissions_csv
from app.services.importer import import_pack

admin_bp = Blueprint("admin", __name__)
logger = logging.getLogger(__name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,40}$")


@admin_bp.route("/export.csv", methods=["GET"])
@admin_required
def export_csv():
    config = current_app.extensions["tw_config"]
    payload = export_submissions_csv(config.db_path)
    return Response(
        payload,
        status=200,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="daily-log-export.csv"'},
    )


@admin_bp.route("/import", methods=["POST"])
@admin_required
def run_import():
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    added, skipped = import_pack(
        db_path=config.db_path,
        import_dir=config.import_dir,
        upload_dir=config.upload_dir,
        portal_data=portal_data,
    )
    logger.info("Work pack import triggered by %s: added=%d skipped=%d", g.current_user["username"], added, skipped)
    return redirect(url_for("portal.home", imported=added, skipped=skipped))


@admin_bp.route("/engine/toggle", methods=["POST"])
@admin_required
def engine_toggle():
    config = current_app.extensions["tw_config"]
    paused = toggle_engine_pause(config.stop_file)
    logger.info("Engine state toggled by %s: paused=%s", g.current_user["username"], paused)
    return redirect(url_for("portal.home"))


@admin_bp.route("/admin/users", methods=["GET", "POST"])
@admin_required
def manage_users():
    config = current_app.extensions["tw_config"]
    portal_data = current_app.extensions["portal_data"]
    error = None
    notice = None

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        display_name = (request.form.get("display_name") or "").strip()
        role = (request.form.get("role") or "member").strip()
        password = request.form.get("password") or ""

        if not USERNAME_RE.match(username):
            error = "Username must be 3-40 characters (letters, numbers, dot, dash, underscore)."
        elif not display_name:
            error = "Display name is required."
        elif role not in {"admin", "member"}:
            error = "Invalid role selected."
        else:
            pw_err = validate_password_strength(password)
            if pw_err:
                error = pw_err

        if not error:
            with db_connection(config.db_path) as conn:
                if get_user_by_username(conn, username) is not None:
                    error = f"Username '{username}' already exists."

        if not error:
            pw_hash = hash_password(password)
            with db_transaction(config.db_path) as conn:
                create_user(conn, username, display_name, role, pw_hash)
            logger.info("Admin %s created user=%s role=%s", g.current_user["username"], username, role)
            notice = f"Created {role} account '{username}'."

    with db_connection(config.db_path) as conn:
        users = list_users(conn)

    return render_template(
        "users.html",
        users=users,
        team=portal_data.team,
        error=error,
        notice=notice,
    ), (400 if error else 200)


@admin_bp.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id: int):
    config = current_app.extensions["tw_config"]
    if user_id == g.current_user["id"]:
        return redirect(url_for("admin.manage_users"))

    with db_transaction(config.db_path) as conn:
        target = get_user_by_id(conn, user_id)
        if target is None:
            return redirect(url_for("admin.manage_users"))
        if target["role"] == "admin" and target["is_active"] and count_users(conn, role="admin") <= 1:
            return redirect(url_for("admin.manage_users"))
        set_user_active(conn, user_id, not bool(target["is_active"]))

    return redirect(url_for("admin.manage_users"))
