"""Authentication, CSRF, RBAC, rate limiting, and session security tests."""

from __future__ import annotations

from app import create_app
from tests.conftest import extract_csrf, login_as


def test_unauthenticated_routes_redirect_to_login(client):
    for path in ("/", "/submit", "/work", "/tasks", "/file/1", "/export.csv", "/admin/users"):
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


def test_login_logout_and_open_redirect_protection(client):
    page = client.get("/login?next=https://evil.example/phish")
    assert page.status_code == 200
    token = extract_csrf(page.data)

    resp = client.post(
        "/login?next=https://evil.example/phish",
        data={"username": "ceo", "password": "StrongCeoPassword!2026", "_csrf_token": token},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert resp.headers["Location"] == "/"
    cookie_header = resp.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie_header
    assert "SameSite=Lax" in cookie_header

    home = client.get("/")
    assert home.status_code == 200
    logout_token = extract_csrf(home.data)
    out = client.post("/logout", data={"_csrf_token": logout_token}, follow_redirects=False)
    assert out.status_code == 302
    assert "/login" in out.headers["Location"]

    after_logout = client.get("/", follow_redirects=False)
    assert after_logout.status_code == 302


def test_csrf_blocks_missing_token_and_cross_origin(client):
    login_as(client, "ceo", "StrongCeoPassword!2026")
    # Missing CSRF token
    resp = client.post("/engine/toggle", data={}, follow_redirects=False)
    assert resp.status_code == 403

    # Valid CSRF token but mismatched Origin
    home = client.get("/")
    token = extract_csrf(home.data)
    bad_origin = client.post(
        "/engine/toggle",
        data={"_csrf_token": token},
        headers={"Origin": "https://attacker.example"},
        follow_redirects=False,
    )
    assert bad_origin.status_code == 403


def test_login_rate_limiter_locks_after_repeated_failures(client):
    page = client.get("/login")
    token = extract_csrf(page.data)
    for _ in range(5):
        r = client.post(
            "/login",
            data={"username": "ceo", "password": "wrong-password", "_csrf_token": token},
        )
        assert r.status_code == 401
        token = extract_csrf(r.data)

    blocked = client.post(
        "/login",
        data={"username": "ceo", "password": "StrongCeoPassword!2026", "_csrf_token": token},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_rbac_member_cannot_access_admin_actions(client):
    login_as(client, "aarav", "MemberPass!2026")
    assert client.get("/export.csv").status_code == 403
    assert client.get("/admin/users").status_code == 403

    home = client.get("/")
    token = extract_csrf(home.data)
    assert client.post("/import", data={"_csrf_token": token}).status_code == 403
    assert client.post("/engine/toggle", data={"_csrf_token": token}).status_code == 403
    assert (
        client.post(
            "/work/1/review",
            data={"review_status": "Approved", "_csrf_token": token},
        ).status_code
        == 403
    )


def test_member_isolation_when_members_see_all_work_disabled(isolated_env):
    isolated_env["TW_MEMBERS_SEE_ALL_WORK"] = "0"
    app = create_app(isolated_env, run_import_on_start=False, load_env_file=False)
    from app.db.connection import db_transaction
    from app.db.repositories import create_user
    from app.security.auth import hash_password

    with db_transaction(app.extensions["tw_config"].db_path) as conn:
        create_user(conn, "aarav", "Aarav Mehta", "member", hash_password("MemberPass!2026"))

    c = app.test_client()
    login_as(c, "aarav", "MemberPass!2026")
    # Submission 2 in portal.db belongs to Ananya Rao -> forbidden to Aarav
    resp_other = c.get("/work/2")
    assert resp_other.status_code == 403
    # Submission 1 belongs to Aarav Mehta -> allowed
    resp_own = c.get("/work/1")
    assert resp_own.status_code == 200


def test_password_strength_minimum_eight_chars():
    from app.security.auth import validate_password_strength

    assert validate_password_strength("short7") is not None
    assert validate_password_strength("Abcd@123") is None
