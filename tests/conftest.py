"""Pytest fixtures for isolated Trader's Workbook Team Portal tests."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest

from app import create_app
from app.config import BASE_DIR
from app.db.connection import db_transaction
from app.db.repositories import create_user
from app.security.auth import hash_password


@pytest.fixture()
def isolated_env(tmp_path: Path):
    data_dir = tmp_path / "data"
    upload_dir = tmp_path / "uploads"
    import_dir = tmp_path / "import"
    context_dir = tmp_path / "context"

    data_dir.mkdir(parents=True)
    upload_dir.mkdir(parents=True)
    shutil.copy2(BASE_DIR / "data" / "team.csv", data_dir / "team.csv")
    shutil.copy2(BASE_DIR / "data" / "tasks.csv", data_dir / "tasks.csv")
    if (BASE_DIR / "data" / "portal.db").is_file():
        test_db = data_dir / "portal.db"
        shutil.copy2(BASE_DIR / "data" / "portal.db", test_db)
        conn = sqlite3.connect(str(test_db))
        try:
            has_users = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'"
            ).fetchone()
            if has_users:
                conn.execute("DELETE FROM users")
                conn.commit()
        finally:
            conn.close()
    if (BASE_DIR / "uploads").is_dir():
        shutil.copytree(BASE_DIR / "uploads", upload_dir, dirs_exist_ok=True)
    if (BASE_DIR / "import").is_dir():
        shutil.copytree(BASE_DIR / "import", import_dir)
    if (BASE_DIR / "context").is_dir():
        shutil.copytree(BASE_DIR / "context", context_dir)

    return {
        "TW_ENV": "testing",
        "TW_TESTING": "1",
        "TW_DEBUG": "0",
        "TW_SECRET_KEY": "a" * 64,
        "TW_SESSION_COOKIE_SECURE": "0",
        "TW_DATA_DIR": str(data_dir),
        "TW_UPLOAD_DIR": str(upload_dir),
        "TW_IMPORT_DIR": str(import_dir),
        "TW_CONTEXT_DIR": str(context_dir),
        "TW_ADMIN_USERNAME": "ceo",
        "TW_ADMIN_DISPLAY_NAME": "CEO",
        "TW_ADMIN_PASSWORD": "StrongCeoPassword!2026",
        "TW_ALLOW_WEEKENDS": "1",
        "TW_LOGIN_MAX_ATTEMPTS": "5",
    }


@pytest.fixture()
def app_instance(isolated_env):
    app = create_app(isolated_env, run_import_on_start=False, load_env_file=False)
    # Create a standard team member account for RBAC tests
    cfg = app.extensions["tw_config"]
    with db_transaction(cfg.db_path) as conn:
        create_user(
            conn,
            username="aarav",
            display_name="Aarav Mehta",
            role="member",
            password_hash=hash_password("MemberPass!2026"),
        )
        create_user(
            conn,
            username="ananya",
            display_name="Ananya Rao",
            role="member",
            password_hash=hash_password("MemberPass!2026"),
        )
    return app


@pytest.fixture()
def client(app_instance):
    return app_instance.test_client()


def extract_csrf(html_bytes: bytes) -> str:
    import re

    text = html_bytes.decode("utf-8", "replace")
    m = re.search(r'name="_csrf_token"\s+value="([^"]+)"', text)
    assert m, "CSRF token not found in rendered HTML"
    return m.group(1)


def login_as(client, username: str, password: str) -> None:
    page = client.get("/login")
    token = extract_csrf(page.data)
    resp = client.post(
        "/login",
        data={"username": username, "password": password, "_csrf_token": token},
        follow_redirects=False,
    )
    assert resp.status_code == 302
