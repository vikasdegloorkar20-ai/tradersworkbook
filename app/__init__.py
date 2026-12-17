"""Flask application factory for Trader's Workbook Team Portal."""

from __future__ import annotations

import logging
import sys
from datetime import timedelta
from typing import Any, Mapping

from flask import Flask, g, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import AppConfig, load_config
from app.db.schema import init_db
from app.routes import admin_bp, auth_bp, files_bp, health_bp, portal_bp
from app.security.auth import LoginRateLimiter, bootstrap_admin_from_env, load_current_user
from app.security.csrf import generate_csrf_token, validate_csrf_request
from app.security.files import slugify
from app.services.csv_loader import load_portal_data, seed_portal_data
from app.services.formatting import human_size, safe_long_date, short_date
from app.services.importer import import_pack


def _configure_logging(config: AppConfig) -> None:
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
        )
        root.addHandler(handler)
    root.setLevel(logging.DEBUG if config.debug else logging.INFO)


def create_app(
    overrides: Mapping[str, Any] | None = None,
    *,
    run_import_on_start: bool = True,
    load_env_file: bool = True,
) -> Flask:
    """Create and configure the Flask portal application."""
    config = load_config(overrides=overrides, load_env_file=load_env_file)
    _configure_logging(config)

    init_db(config.db_path, config.data_dir, config.upload_dir)
    seeded = seed_portal_data(config.data_dir, config.base_dir / "data")
    if seeded:
        logging.getLogger(__name__).info(
            "Seeded reference CSVs into %s: %s", config.data_dir, ", ".join(seeded)
        )
    portal_data = load_portal_data(config.data_dir)
    bootstrap_admin_from_env(config)

    if run_import_on_start:
        added, skipped = import_pack(
            db_path=config.db_path,
            import_dir=config.import_dir,
            upload_dir=config.upload_dir,
            portal_data=portal_data,
        )
        if added or skipped:
            logging.getLogger(__name__).info(
                "Work pack startup check: added=%d skipped=%d", added, skipped
            )

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
        static_url_path="/static",
    )
    app.config["SECRET_KEY"] = config.secret_key
    app.config["DEBUG"] = config.debug
    app.config["TESTING"] = config.testing
    app.config["MAX_CONTENT_LENGTH"] = config.max_bytes + 1024 * 1024
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = config.session_cookie_secure
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=config.session_hours)

    if config.trust_proxy:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)  # type: ignore[method-assign]

    app.extensions["tw_config"] = config
    app.extensions["portal_data"] = portal_data
    app.extensions["login_limiter"] = LoginRateLimiter(
        max_attempts=config.login_max_attempts,
        window_seconds=config.login_window_seconds,
    )

    # Register blueprints
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(portal_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(admin_bp)

    # Template globals & filters
    css_file = config.base_dir / "app" / "static" / "css" / "style.css"
    js_file = config.base_dir / "app" / "static" / "js" / "submit.js"
    asset_ver = str(
        int(max(css_file.stat().st_mtime if css_file.exists() else 0, js_file.stat().st_mtime if js_file.exists() else 0))
    )
    app.jinja_env.globals["csrf_token"] = generate_csrf_token
    app.jinja_env.globals["scope_label"] = config.scope_label
    app.jinja_env.globals["asset_version"] = asset_ver
    app.jinja_env.filters["slug"] = slugify
    app.jinja_env.filters["short_date"] = short_date
    app.jinja_env.filters["long_date"] = safe_long_date
    app.jinja_env.filters["human_size"] = human_size

    @app.context_processor
    def inject_user():
        import datetime as _dt

        now_d = _dt.date.today()
        return {
            "current_user": g.get("current_user"),
            "session_holiday": now_d.weekday() >= 5,
            "session_date_iso": now_d.isoformat(),
        }

    @app.before_request
    def security_before_request():
        load_current_user(config)
        if request.endpoint == "static":
            return
        validate_csrf_request()

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
        if request.endpoint != "static":
            response.headers.setdefault("Cache-Control", "no-store")
        if config.session_cookie_secure or request.is_secure:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(429)
    def handle_http_error(exc: HTTPException):
        code = exc.code or 500
        messages = {
            400: ("Bad request", "The request could not be processed. Check your input and try again."),
            403: ("Access denied", exc.description or "You do not have permission to perform this action."),
            404: ("Page not found", "Check the address, or go back to Today."),
            413: ("Upload too large", f"The upload exceeds the {config.max_mb} MB limit."),
            429: ("Too many requests", "Please wait a moment before trying again."),
        }
        heading, message = messages.get(code, ("Request error", "Something went wrong."))
        return (
            render_template("error.html", title=heading, heading=heading, message=message),
            code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        logging.getLogger(__name__).exception("Unhandled portal error: %s", type(exc).__name__)
        return (
            render_template(
                "error.html",
                title="Something went wrong",
                heading="Something went wrong",
                message="An unexpected error occurred. Please check the server logs.",
            ),
            500,
        )

    return app


def __getattr__(name: str) -> Any:
    """Lazy WSGI fallback so `gunicorn app:app` works alongside `wsgi:app`."""
    if name == "app":
        instance = create_app()
        globals()["app"] = instance
        return instance
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
