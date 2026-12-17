"""Tests for file upload security, path traversal protection, and authenticated downloads."""

from __future__ import annotations

import datetime as dt
import io
from pathlib import Path

from app import create_app
from app.db.connection import db_transaction
from app.db.repositories import create_user
from app.security.auth import hash_password
from app.security.files import resolve_safe_upload_path, safe_filename
from tests.conftest import extract_csrf, login_as


def test_rejects_disallowed_file_extensions(client):
    login_as(client, "ceo", "StrongCeoPassword!2026")
    token = extract_csrf(client.get("/submit").data)

    for bad_name in ("payload.exe", "evil.html", "vector.svg", "script.sh"):
        resp = client.post(
            "/submit",
            data={
                "_csrf_token": token,
                "work_date": dt.date.today().isoformat(),
                "employee": "Vikram Nair",
                "task_id": "TW-003",
                "summary": "Trying disallowed file type",
                "status": "In Progress",
                "files": (io.BytesIO(b"malicious"), bad_name),
            },
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400
        assert b"Unsupported file type" in resp.data
        token = extract_csrf(resp.data)


def test_rejects_oversized_upload(isolated_env):
    isolated_env["TW_MAX_MB"] = "1"
    app = create_app(isolated_env, run_import_on_start=False, load_env_file=False)
    c = app.test_client()
    login_as(c, "ceo", "StrongCeoPassword!2026")
    token = extract_csrf(c.get("/submit").data)

    big_payload = b"A" * (1024 * 1024 + 50)
    resp = c.post(
        "/submit",
        data={
            "_csrf_token": token,
            "work_date": dt.date.today().isoformat(),
            "employee": "Vikram Nair",
            "task_id": "TW-003",
            "summary": "Too large",
            "status": "In Progress",
            "files": (io.BytesIO(big_payload), "big.txt"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert b"add up to more than 1 MB" in resp.data


def test_path_traversal_guards(tmp_path: Path):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    assert resolve_safe_upload_path(upload_dir, "../../etc/passwd") is None
    assert resolve_safe_upload_path(upload_dir, "../portal.db") is None
    assert safe_filename("../../evil<script>.txt") == "evil_script_.txt"


def test_file_download_requires_access(isolated_env):
    isolated_env["TW_MEMBERS_SEE_ALL_WORK"] = "0"
    app = create_app(isolated_env, run_import_on_start=False, load_env_file=False)
    with db_transaction(app.extensions["tw_config"].db_path) as conn:
        create_user(conn, "aarav", "Aarav Mehta", "member", hash_password("MemberPass!2026"))

    c = app.test_client()
    login_as(c, "aarav", "MemberPass!2026")
    # File 1 belongs to Aarav (submission 1); File 2 belongs to Ananya (submission 2)
    assert c.get("/file/1").status_code == 200
    assert c.get("/file/2").status_code == 403
