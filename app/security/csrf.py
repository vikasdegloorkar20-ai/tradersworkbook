"""Per-session CSRF token generation and origin validation."""

from __future__ import annotations

import hmac
import secrets
from urllib.parse import urlparse

from flask import abort, request, session

CSRF_SESSION_KEY = "_csrf_token"


def generate_csrf_token() -> str:
    """Return the current session's CSRF token, creating one if absent."""
    token = session.get(CSRF_SESSION_KEY)
    if not isinstance(token, str) or len(token) < 32:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


def _same_origin_header_ok() -> bool:
    """Validate Origin (or Referer if Origin omitted) against the request host."""
    host = request.host
    origin = request.headers.get("Origin")
    if origin:
        return urlparse(origin).netloc == host

    referer = request.headers.get("Referer")
    if referer:
        return urlparse(referer).netloc == host

    # Allow missing Origin/Referer only when the cryptographic CSRF token matches,
    # while blocking mismatched Origin/Referer unconditionally.
    return True


def validate_csrf_request() -> None:
    """Verify Origin/Referer and per-session CSRF token on mutating requests."""
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return

    if not _same_origin_header_ok():
        abort(403, description="Cross-origin request blocked.")

    expected = session.get(CSRF_SESSION_KEY)
    submitted = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token")
    if (
        not isinstance(expected, str)
        or not isinstance(submitted, str)
        or not hmac.compare_digest(expected, submitted)
    ):
        abort(403, description="Invalid or missing CSRF token. Reload the page and try again.")
