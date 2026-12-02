"""Tests for administrator authentication, authorization, and CSRF enforcement."""

from tests.conftest import extract_csrf_token, login_as_admin


def test_unauthenticated_cannot_access_admin_routes(client, sample_announcements):
    """Protected admin routes must redirect unauthenticated visitors to login."""
    published = sample_announcements["published"]

    for path in (
        "/admin/",
        "/admin/announcements",
        "/admin/announcements/create",
        f"/admin/announcements/{published.id}",
        f"/admin/announcements/{published.id}/edit",
    ):
        resp = client.get(path)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]


def test_admin_login_valid_and_invalid_credentials(client, admin_user):
    """Valid credentials grant dashboard access; invalid credentials are rejected."""
    get_resp = client.get("/auth/login")
    token = extract_csrf_token(get_resp.data)

    bad_resp = client.post(
        "/auth/login",
        data={
            "csrf_token": token,
            "identifier": "umbb_admin",
            "password": "WrongPassword!",
        },
        follow_redirects=True,
    )
    assert bad_resp.status_code == 200
    assert "Invalid credentials" in bad_resp.data.decode("utf-8")

    good_resp = login_as_admin(client)
    assert good_resp.status_code == 200
    assert "Administration Dashboard" in good_resp.data.decode("utf-8")


def test_admin_logout_blocks_subsequent_admin_access(client, admin_user):
    """Signing out via POST invalidates the session."""
    dash_resp = login_as_admin(client)
    assert dash_resp.status_code == 200

    token = extract_csrf_token(dash_resp.data)
    logout_resp = client.post(
        "/auth/logout",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert logout_resp.status_code == 200
    assert "signed out" in logout_resp.data.decode("utf-8").lower()

    protected_resp = client.get("/admin/")
    assert protected_resp.status_code == 302
    assert "/auth/login" in protected_resp.headers["Location"]


def test_login_rejects_missing_csrf_token(client, admin_user):
    """POST requests without a valid CSRF token must fail with 400."""
    resp = client.post(
        "/auth/login",
        data={"identifier": "umbb_admin", "password": "StrongPass123!"},
    )
    assert resp.status_code == 400
