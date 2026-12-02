"""Tests for public UMBB university pages and visibility rules."""


def test_homepage_loads_with_umbb_branding(client, sample_department, sample_announcements):
    """Homepage renders UMBB identity, departments, and only published announcements."""
    response = client.get("/")
    assert response.status_code == 200
    body = response.data.decode("utf-8")
    assert "UMBB" in body
    assert "Université M’Hamed Bougara de Boumerdès" in body
    assert sample_department.name in body
    assert sample_announcements["published"].title in body
    assert sample_announcements["draft"].title not in body


def test_departments_page_and_detail(client, sample_department):
    """Departments list and detail routes display PostgreSQL-backed records."""
    list_resp = client.get("/departments")
    assert list_resp.status_code == 200
    assert sample_department.name in list_resp.data.decode("utf-8")

    detail_resp = client.get(f"/departments/{sample_department.slug}")
    assert detail_resp.status_code == 200
    assert sample_department.description in detail_resp.data.decode("utf-8")

    missing_resp = client.get("/departments/non-existent-department")
    assert missing_resp.status_code == 404


def test_public_announcements_hide_drafts(client, sample_announcements):
    """Public announcements listing and details must never expose draft items."""
    published = sample_announcements["published"]
    draft = sample_announcements["draft"]

    list_resp = client.get("/announcements")
    assert list_resp.status_code == 200
    body = list_resp.data.decode("utf-8")
    assert published.title in body
    assert draft.title not in body

    pub_detail = client.get(f"/announcements/{published.slug}")
    assert pub_detail.status_code == 200
    assert published.content in pub_detail.data.decode("utf-8")

    pub_by_id = client.get(f"/announcements/id/{published.id}")
    assert pub_by_id.status_code == 200
    assert published.title in pub_by_id.data.decode("utf-8")

    draft_by_slug = client.get(f"/announcements/{draft.slug}")
    assert draft_by_slug.status_code == 404

    draft_by_id = client.get(f"/announcements/id/{draft.id}")
    assert draft_by_id.status_code == 404


def test_health_endpoint(client):
    """Health check endpoint reports healthy database connectivity."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "healthy", "database": "connected"}
