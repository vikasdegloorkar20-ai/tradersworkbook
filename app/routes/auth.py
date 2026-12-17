"""Authentication routes: login, logout, and password change."""

from __future__ import annotations

import logging
import time
from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.db.connection import db_connection, db_transaction
from app.db.repositories import (
    count_users,
    get_user_by_id,
    get_user_by_username,
    update_user_password,
)
from app.security.auth import (
    check_password,
    hash_password,
    login_required,
    validate_password_strength,
)
from app.security.csrf import generate_csrf_token

auth_bp = Blueprint("auth", __name__)
logger = logging.getLogger(__name__)


def _safe_next_url(raw_next: str | None) -> str:
    if not raw_next:
        return url_for("portal.home")
    parsed = urlparse(raw_next)
    if parsed.scheme or parsed.netloc:
        return url_for("portal.home")
    if not raw_next.startswith("/") or raw_next.startswith("//"):
        return url_for("portal.home")
    return raw_next


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.get("current_user") is not None:
        return redirect(url_for("portal.home"))

    config = current_app.extensions["tw_config"]
    limiter = current_app.extensions["login_limiter"]
    next_url = _safe_next_url(request.values.get("next"))

    with db_connection(config.db_path) as conn:
        has_users = count_users(conn) > 0

    if request.method == "GET":
        generate_csrf_token()
        return render_template(
            "login.html",
            error=None,
            username="",
            next_url=next_url,
            has_users=has_users,
        )

    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    client_ip = request.remote_addr or "unknown"
    rate_key = f"{client_ip}:{username.lower()}"

    limited, retry_after = limiter.is_limited(rate_key)
    if limited:
        logger.warning("Rate-limited login attempt ip=%s user=%s", client_ip, username)
        return (
            render_template(
                "login.html",
                error=f"Too many failed login attempts. Try again in {retry_after} seconds.",
                username=username,
                next_url=next_url,
                has_users=has_users,
            ),
            429,
            {"Retry-After": str(retry_after)},
        )

    with db_connection(config.db_path) as conn:
        user = get_user_by_username(conn, username)

    if user is None or not user["is_active"] or not check_password(user["password_hash"], password):
        limiter.record_failure(rate_key)
        logger.warning("Failed login attempt ip=%s user=%s", client_ip, username)
        return (
            render_template(
                "login.html",
                error="Invalid username or password.",
                username=username,
                next_url=next_url,
                has_users=has_users,
            ),
            401,
        )

    limiter.reset(rate_key)
    # Clear old session before setting authenticated session (prevents session fixation)
    session.clear()
    session.permanent = True
    session["user_id"] = int(user["id"])
    session["login_ts"] = time.time()
    generate_csrf_token()

    logger.info("User logged in user=%s role=%s", user["username"], user["role"])
    return redirect(next_url)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    user = g.current_user
    session.clear()
    logger.info("User logged out user=%s", user["username"])
    return redirect(url_for("auth.login"))


@auth_bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    config = current_app.extensions["tw_config"]
    user = g.current_user
    if request.method == "GET":
        return render_template("password.html", error=None, success=False)

    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""

    with db_connection(config.db_path) as conn:
        db_user = get_user_by_id(conn, int(user["id"]))

    if db_user is None or not check_password(db_user["password_hash"], current_pw):
        return render_template("password.html", error="Current password is incorrect.", success=False), 400
    if new_pw != confirm_pw:
        return render_template("password.html", error="New passwords do not match.", success=False), 400
    pw_err = validate_password_strength(new_pw)
    if pw_err:
        return render_template("password.html", error=pw_err, success=False), 400

    pw_hash = hash_password(new_pw)
    with db_transaction(config.db_path) as conn:
        update_user_password(conn, int(user["id"]), pw_hash)

    logger.info("Password changed user=%s", user["username"])
    return render_template("password.html", error=None, success=True)
