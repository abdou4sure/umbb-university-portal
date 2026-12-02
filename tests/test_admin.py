"""Tests for protected administrator CRUD operations on announcements."""

from app.extensions import db
from app.models import Announcement
from tests.conftest import extract_csrf_token, login_as_admin


def test_admin_create_read_update_delete_announcement(client, admin_user):
    """Administrator can create, inspect, update, and POST-delete an announcement."""
    login_as_admin(client)

    # Create (Draft first)
    create_page = client.get("/admin/announcements/create")
    assert create_page.status_code == 200
    token = extract_csrf_token(create_page.data)

    create_resp = client.post(
        "/admin/announcements/create",
        data={
            "csrf_token": token,
            "title": "New Cloud Lab Session",
            "category": "Academic",
            "status": "draft",
            "featured_image_url": "",
            "content": "Initial draft content for the UMBB cloud computing lab.",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert "New Cloud Lab Session" in create_resp.data.decode("utf-8")

    created = Announcement.query.filter_by(title="New Cloud Lab Session").first()
    assert created is not None
    assert created.status == "draft"
    assert created.published_at is None

    # Confirm draft is hidden publicly
    assert client.get(f"/announcements/{created.slug}").status_code == 404

    # Edit and publish
    edit_page = client.get(f"/admin/announcements/{created.id}/edit")
    assert edit_page.status_code == 200
    edit_token = extract_csrf_token(edit_page.data)

    edit_resp = client.post(
        f"/admin/announcements/{created.id}/edit",
        data={
            "csrf_token": edit_token,
            "title": "Updated Cloud Lab Session",
            "category": "Events",
            "status": "published",
            "featured_image_url": "https://example.com/umbb-lab.jpg",
            "content": "Updated and published details for students at UMBB.",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert "Updated Cloud Lab Session" in edit_resp.data.decode("utf-8")

    db.session.refresh(created)
    assert created.status == "published"
    assert created.published_at is not None

    # Confirm now visible on public detail route
    pub_resp = client.get(f"/announcements/{created.slug}")
    assert pub_resp.status_code == 200
    assert "Updated and published details" in pub_resp.data.decode("utf-8")

    # Delete must not accept GET
    get_delete = client.get(f"/admin/announcements/{created.id}/delete")
    assert get_delete.status_code == 405

    # Delete via POST with CSRF token
    detail_page = client.get(f"/admin/announcements/{created.id}")
    del_token = extract_csrf_token(detail_page.data)
    del_resp = client.post(
        f"/admin/announcements/{created.id}/delete",
        data={"csrf_token": del_token},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200
    assert db.session.get(Announcement, created.id) is None
