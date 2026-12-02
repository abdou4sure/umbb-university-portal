"""Tests for database models, constraints, relationships, and slug generation."""

import pytest

from app.extensions import db
from app.models import Administrator, Announcement
from app.services.announcement_service import create_announcement, update_announcement


def test_password_hashing_never_stores_plaintext(app):
    """Administrator passwords are stored hashed and verified securely."""
    admin = Administrator(username="hash_tester", email="hash@umbb-demo.local")
    admin.set_password("MySecretPassword99")
    db.session.add(admin)
    db.session.commit()

    assert admin.password_hash != "MySecretPassword99"
    assert admin.check_password("MySecretPassword99") is True
    assert admin.check_password("wrong") is False


def test_slug_collision_handling(app, admin_user):
    """Creating announcements with identical titles produces unique slugs."""
    first = create_announcement(
        title="Semester Schedule",
        content="First notice content for semester schedule.",
        category="Academic",
        status="published",
        admin=admin_user,
    )
    second = create_announcement(
        title="Semester Schedule",
        content="Second notice content with the same title.",
        category="Academic",
        status="published",
        admin=admin_user,
    )

    assert first.slug == "semester-schedule"
    assert second.slug == "semester-schedule-2"
    assert first.author.id == admin_user.id


def test_invalid_status_raises_value_error(app, admin_user):
    """Announcement status validation rejects unsupported states."""
    with pytest.raises(ValueError):
        Announcement(
            title="Invalid Status Test",
            slug="invalid-status-test",
            content="Testing invalid status handling.",
            category="General",
            status="archived",
            admin_id=admin_user.id,
        )


def test_status_transition_updates_published_timestamp(app, admin_user):
    """Publishing sets published_at and reverting to draft clears it."""
    ann = create_announcement(
        title="Timestamp Transition",
        content="Testing publication timestamp behavior.",
        category="General",
        status="draft",
        admin=admin_user,
    )
    assert ann.published_at is None

    update_announcement(
        ann,
        title=ann.title,
        content=ann.content,
        category=ann.category,
        status="published",
    )
    assert ann.published_at is not None

    update_announcement(
        ann,
        title=ann.title,
        content=ann.content,
        category=ann.category,
        status="draft",
    )
    assert ann.published_at is None


def test_normalize_database_url_handles_render_and_standard_schemes():
    """Render postgres:// and standard postgresql:// URLs normalize to psycopg v3."""
    from config import normalize_database_url

    assert (
        normalize_database_url("postgres://u:p@host:5432/db")
        == "postgresql+psycopg://u:p@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://u:p@host:5432/db")
        == "postgresql+psycopg://u:p@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql+psycopg://u:p@host:5432/db")
        == "postgresql+psycopg://u:p@host:5432/db"
    )


def test_cli_bootstrap_admin_and_seed_demo(app, monkeypatch):
    """CLI commands idempotently bootstrap the first admin and seed UMBB demo data."""
    monkeypatch.setenv("ADMIN_USERNAME", "cli_admin")
    monkeypatch.setenv("ADMIN_EMAIL", "cli_admin@umbb-demo.local")
    monkeypatch.setenv("ADMIN_PASSWORD", "CliStrongPass123!")

    runner = app.test_cli_runner()

    res1 = runner.invoke(args=["bootstrap-admin"])
    assert res1.exit_code == 0
    assert "Bootstrapped initial administrator 'cli_admin'" in res1.output

    # Running a second time is idempotent
    res2 = runner.invoke(args=["bootstrap-admin"])
    assert res2.exit_code == 0
    assert "already exists" in res2.output

    seed_res1 = runner.invoke(args=["seed-demo"])
    assert seed_res1.exit_code == 0
    assert "6 departments added, 4 announcements added" in seed_res1.output

    seed_res2 = runner.invoke(args=["seed-demo"])
    assert seed_res2.exit_code == 0
    assert "0 departments added, 0 announcements added" in seed_res2.output

