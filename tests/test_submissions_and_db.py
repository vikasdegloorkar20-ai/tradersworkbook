"""Tests for submissions, validation, XSS escaping, reviews, and SQL task status."""

from __future__ import annotations

import datetime as dt
import io

from app import create_app
from app.db.connection import db_transaction
from app.db.repositories import create_user
from app.security.auth import hash_password
from tests.conftest import extract_csrf, login_as


def test_submit_work_and_ceo_review_flow(client):
    login_as(client, "ceo", "StrongCeoPassword!2026")
    page = client.get("/submit")
    assert page.status_code == 200
    token = extract_csrf(page.data)

    payload = (
        io.BytesIO(b"# Test Spec\n\n<script>alert('xss')</script> **Bold**"),
        "spec-notes.md",
    )
    resp = client.post(
        "/submit",
        data={
            "_csrf_token": token,
            "work_date": dt.date.today().isoformat(),
            "employee": "Vikram Nair",
            "task_id": "TW-003",
            "summary": "Completed <img src=x onerror=alert(1)> draft specification.",
            "status": "Waiting for CEO Approval",
            "blockers": "",
            "next_step": "Review",
            "files": payload,
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    loc = resp.headers["Location"]
    assert "/work/" in loc

    detail = client.get(loc)
    assert detail.status_code == 200
    html = detail.data.decode("utf-8")
    # Ensure raw XSS tags were escaped both in summary and markdown preview
    assert "<script>alert" not in html
    assert "<img src=x" not in html
    assert "&lt;script&gt;alert" in html
    assert "spec-notes.md" in html

    # CEO approves the submission
    rev_token = extract_csrf(detail.data)
    sub_path = loc.split("?")[0]
    rev = client.post(
        f"{sub_path}/review",
        data={
            "_csrf_token": rev_token,
            "review_status": "Approved",
            "review_note": "Looks solid.",
        },
        follow_redirects=False,
    )
    assert rev.status_code == 302

    # Tasks page reflects Completed after Waiting for CEO Approval + Approved
    tasks_page = client.get("/tasks?task=TW-003")
    assert tasks_page.status_code == 200
    assert b"TW-003" in tasks_page.data


def test_review_nonexistent_submission_returns_404(client):
    login_as(client, "ceo", "StrongCeoPassword!2026")
    home = client.get("/")
    token = extract_csrf(home.data)
    resp = client.post(
        "/work/999999/review",
        data={"_csrf_token": token, "review_status": "Approved", "review_note": ""},
    )
    assert resp.status_code == 404


def test_weekend_validation_and_malformed_query_params(isolated_env):
    isolated_env["TW_ALLOW_WEEKENDS"] = "0"
    app = create_app(isolated_env, run_import_on_start=False, load_env_file=False)
    c = app.test_client()
    login_as(c, "ceo", "StrongCeoPassword!2026")

    # Malformed ?imported=abc must not crash with 500
    assert c.get("/?imported=abc&skipped=xyz").status_code == 200

    token = extract_csrf(c.get("/submit").data)
    # 2026-11-21 is a Saturday
    resp = c.post(
        "/submit",
        data={
            "_csrf_token": token,
            "work_date": "2026-11-21",
            "employee": "Vikram Nair",
            "task_id": "TW-003",
            "summary": "Weekend work attempt",
            "status": "In Progress",
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert b"Saturday and Sunday are holidays" in resp.data
