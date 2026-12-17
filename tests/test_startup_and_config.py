"""Startup, configuration validation, security headers, and DB migration tests."""

from __future__ import annotations

import pytest

from app import create_app
from app.config import load_config
from app.db.connection import db_connection


def test_production_requires_strong_secret_key(monkeypatch, tmp_path):
    monkeypatch.delenv("TW_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="TW_SECRET_KEY"):
        load_config(
            overrides={
                "TW_ENV": "production",
                "TW_TESTING": "0",
                "TW_SECRET_KEY": "",
                "TW_DATA_DIR": str(tmp_path),
            },
            load_env_file=False,
        )


def test_production_forbids_debug_mode(tmp_path):
    with pytest.raises(RuntimeError, match="TW_DEBUG=1 is forbidden"):
        load_config(
            overrides={
                "TW_ENV": "production",
                "TW_TESTING": "0",
                "TW_DEBUG": "1",
                "TW_SECRET_KEY": "x" * 64,
                "TW_DATA_DIR": str(tmp_path),
            },
            load_env_file=False,
        )


def test_health_and_security_headers(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["Referrer-Policy"] == "same-origin"
    csp = resp.headers["Content-Security-Policy"]
    assert "unsafe-inline" not in csp
    assert "script-src 'self'" in csp
    assert resp.headers["Cache-Control"] == "no-store"


def test_existing_portal_db_records_preserved(app_instance):
    cfg = app_instance.extensions["tw_config"]
    with db_connection(cfg.db_path) as conn:
        sub_count = conn.execute("SELECT COUNT(*) FROM submissions").fetchone()[0]
        file_count = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    assert sub_count == 22
    assert file_count == 23


def test_upgraded_ui_accessibility_and_assets(client):
    from tests.conftest import login_as

    login_as(client, "ceo", "StrongCeoPassword!2026")
    home = client.get("/")
    assert home.status_code == 200
    body = home.data.decode("utf-8")
    assert 'class="skip-link"' in body
    assert 'aria-current="page"' in body
    assert 'class="topbar"' in body
    assert 'class="session-strip"' in body
    assert 'class="kpi-grid"' in body
    assert 'class="board"' in body
    assert 'style="' not in body

    css = client.get("/static/css/style.css")
    assert css.status_code == 200
    assert b"--bull: #00c882" in css.data
    assert b".topbar" in css.data

    js = client.get("/static/js/submit.js")
    assert js.status_code == 200
    assert b"file-preview-list" in js.data


def test_fresh_persistent_disk_seeds_csvs_and_work_pack(tmp_path):
    """Simulate a fresh Render Persistent Disk mount with empty data/upload directories."""
    fresh_data = tmp_path / "var_data" / "data"
    fresh_uploads = tmp_path / "var_data" / "uploads"

    app = create_app(
        overrides={
            "TW_ENV": "production",
            "TW_TESTING": "0",
            "TW_DEBUG": "0",
            "TW_SECRET_KEY": "r" * 64,
            "TW_SESSION_COOKIE_SECURE": "1",
            "TW_TRUST_PROXY": "1",
            "TW_DATA_DIR": str(fresh_data),
            "TW_UPLOAD_DIR": str(fresh_uploads),
            "TW_ADMIN_USERNAME": "ceo",
            "TW_ADMIN_PASSWORD": "RenderAdminPass!2026",
        },
        run_import_on_start=True,
        load_env_file=False,
    )

    assert (fresh_data / "team.csv").is_file()
    assert (fresh_data / "tasks.csv").is_file()
    assert (fresh_data / "portal.db").is_file()
    assert fresh_uploads.is_dir()

    pdata = app.extensions["portal_data"]
    assert len(pdata.team) > 0
    assert len(pdata.tasks) > 0

    with db_connection(app.extensions["tw_config"].db_path) as conn:
        sub_count = conn.execute("SELECT COUNT(*) FROM submissions").fetchone()[0]
        user_count = conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
    assert sub_count == 22
    assert user_count == 1

    c = app.test_client()
    health = c.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok"}


def test_lazy_app_module_attribute_for_gunicorn_app_fallback(monkeypatch, tmp_path):
    import app as app_pkg

    app_pkg.__dict__.pop("app", None)
    monkeypatch.setenv("TW_ENV", "testing")
    monkeypatch.setenv("TW_TESTING", "1")
    monkeypatch.setenv("TW_SECRET_KEY", "z" * 64)
    monkeypatch.setenv("TW_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("TW_UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("TW_ADMIN_USERNAME", "ceo")
    monkeypatch.setenv("TW_ADMIN_PASSWORD", "StrongTestPass!2026")

    try:
        wsgi_app = getattr(app_pkg, "app")
        assert wsgi_app.test_client().get("/health").status_code == 200
    finally:
        app_pkg.__dict__.pop("app", None)
