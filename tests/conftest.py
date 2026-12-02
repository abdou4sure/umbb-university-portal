"""Pytest fixtures for testing the UMBB university portal."""

import re

import pytest

from app import create_app
from app.extensions import db
from app.models import Administrator, Announcement, Department
from app.services.announcement_service import create_announcement, generate_unique_slug


@pytest.fixture()
def app():
    """Create a fresh Flask application backed by an isolated in-memory database."""
    application = create_app(
        "testing",
        config_overrides={
            "SECRET_KEY": "test-secret-key-not-for-production",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        },
    )

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture()
def admin_user(app):
    """Create and persist an active administrator account for testing."""
    admin = Administrator(
        username="umbb_admin",
        email="admin@umbb-demo.local",
        is_active=True,
    )
    admin.set_password("StrongPass123!")
    db.session.add(admin)
    db.session.commit()
    return admin


@pytest.fixture()
def sample_department(app):
    """Create and persist a sample UMBB department."""
    dept = Department(
        name="Department of Computer Science",
        slug=generate_unique_slug(Department, "Department of Computer Science"),
        description="Demonstration Computer Science department at UMBB.",
    )
    db.session.add(dept)
    db.session.commit()
    return dept


@pytest.fixture()
def sample_announcements(app, admin_user):
    """Create one published announcement and one draft announcement."""
    published = create_announcement(
        title="Published Campus Notice",
        content="This published announcement must appear on public UMBB pages.",
        category="Academic",
        status="published",
        admin=admin_user,
    )
    draft = create_announcement(
        title="Internal Draft Notice",
        content="This draft announcement must remain hidden from public visitors.",
        category="Administration",
        status="draft",
        admin=admin_user,
    )
    return {"published": published, "draft": draft}


def extract_csrf_token(html_bytes: bytes) -> str:
    """Extract the hidden CSRF token from a rendered HTML form."""
    html = html_bytes.decode("utf-8")
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    assert match is not None, "CSRF token input not found in response HTML."
    return match.group(1)


def login_as_admin(client, username: str = "umbb_admin", password: str = "StrongPass123!"):
    """Log in through /auth/login including a valid CSRF token."""
    get_resp = client.get("/auth/login")
    token = extract_csrf_token(get_resp.data)
    return client.post(
        "/auth/login",
        data={
            "csrf_token": token,
            "identifier": username,
            "password": password,
        },
        follow_redirects=True,
    )
