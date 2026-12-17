"""Authentication, password hashing, RBAC, and brute-force rate limiting."""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
from functools import wraps
from typing import Any, Callable

from flask import abort, current_app, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.config import PLACEHOLDER_SECRETS, AppConfig
from app.db.connection import db_connection, db_transaction
from app.db.repositories import count_users, create_user, get_user_by_id

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    """Hash a password using scrypt (or PBKDF2-HMAC-SHA256 fallback)."""
    try:
        return generate_password_hash(password, method="scrypt")
    except (AttributeError, ValueError):
        return generate_password_hash(password, method="pbkdf2:sha256:600000")


def check_password(password_hash: str, candidate: str) -> bool:
    """Verify a candidate password against a stored hash."""
    if not password_hash or not candidate:
        return False
    return check_password_hash(password_hash, candidate)


def validate_password_strength(password: str, min_length: int = 8) -> str | None:
    """Return an error string if password is weak, or None if valid."""
    if not password or len(password) < min_length:
        return f"Password must be at least {min_length} characters long."
    if password.strip().lower() in PLACEHOLDER_SECRETS:
        return "Choose a unique password rather than a placeholder."
    if len(set(password)) < 4:
        return "Password is too repetitive. Use a stronger mix of characters."
    return None


class LoginRateLimiter:
    """Thread-safe sliding-window login attempt limiter."""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 300) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def is_limited(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            bucket = self._attempts[key]
            self._prune(bucket, now)
            if len(bucket) >= self.max_attempts:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                return True, retry_after
            return False, 0

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            bucket = self._attempts[key]
            self._prune(bucket, now)
            bucket.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


def load_current_user(config: AppConfig) -> None:
    """Populate g.current_user from the signed session cookie if valid and unexpired."""
    g.current_user = None
    user_id = session.get("user_id")
    login_ts = session.get("login_ts")
    if not isinstance(user_id, int) or not isinstance(login_ts, (int, float)):
        return

    if time.time() - float(login_ts) > config.session_hours * 3600:
        session.clear()
        return

    with db_connection(config.db_path) as conn:
        user = get_user_by_id(conn, user_id)

    if user is None or not user["is_active"]:
        session.clear()
        return

    g.current_user = {
        "id": int(user["id"]),
        "username": user["username"],
        "display_name": user["display_name"],
        "role": user["role"],
    }


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated user for a route."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if g.get("current_user") is None:
            next_url = request.full_path if request.query_string else request.path
            return redirect(url_for("auth.login", next=next_url))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated admin (CEO) user."""

    @wraps(view)
    @login_required
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        user = g.get("current_user")
        if not user or user.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def can_access_submission(user: dict[str, Any], submission_employee: str, config: AppConfig) -> bool:
    """Check whether the user is permitted to view/download a submission."""
    if user["role"] == "admin":
        return True
    if config.members_see_all_work:
        return True
    return submission_employee == user["display_name"]


def bootstrap_admin_from_env(config: AppConfig) -> bool:
    """Create the initial admin account from env vars when no admin exists yet.

    Returns True if a new admin user was created. Never creates a hardcoded password.
    """
    with db_connection(config.db_path) as conn:
        admin_count = count_users(conn, role="admin")
    if admin_count > 0:
        return False

    if not config.admin_username or not config.admin_password:
        logger.warning(
            "No admin users exist in portal.db. Set TW_ADMIN_USERNAME and TW_ADMIN_PASSWORD "
            "or run 'python scripts/init_db.py --create-admin' to create an account."
        )
        return False

    pw_err = validate_password_strength(config.admin_password)
    if pw_err:
        raise RuntimeError(f"Invalid TW_ADMIN_PASSWORD: {pw_err}")

    pw_hash = hash_password(config.admin_password)
    with db_transaction(config.db_path) as conn:
        if count_users(conn, role="admin") == 0:
            create_user(
                conn,
                username=config.admin_username,
                display_name=config.admin_display_name,
                role="admin",
                password_hash=pw_hash,
            )
            logger.info("Bootstrapped initial admin user '%s'.", config.admin_username)
            return True
    return False
