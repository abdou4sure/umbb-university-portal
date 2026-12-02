"""Business logic for announcements, slug generation, and dashboard metrics."""

import re
import unicodedata
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Administrator, Announcement, Department


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def slugify(text: str) -> str:
    """Convert arbitrary text into a clean ASCII URL slug."""
    normalized = unicodedata.normalize("NFKD", text or "")
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text.lower()).strip("-")
    return cleaned or "item"


def generate_unique_slug(model_cls, text: str, exclude_id: int | None = None) -> str:
    """Generate a unique slug for the given SQLAlchemy model, handling collisions."""
    base_slug = slugify(text)[:200]
    candidate = base_slug
    counter = 2

    while True:
        query = db.session.query(model_cls.id).filter(model_cls.slug == candidate)
        if exclude_id is not None:
            query = query.filter(model_cls.id != exclude_id)
        if query.first() is None:
            return candidate
        suffix = f"-{counter}"
        candidate = f"{base_slug[: 200 - len(suffix)]}{suffix}"
        counter += 1


def create_announcement(
    *,
    title: str,
    content: str,
    category: str,
    status: str,
    admin: Administrator,
    featured_image_url: str | None = None,
) -> Announcement:
    """Create and persist a new announcement in PostgreSQL."""
    normalized_status = status.strip().lower()
    now = utcnow()

    announcement = Announcement(
        title=title.strip(),
        slug=generate_unique_slug(Announcement, title),
        content=content.strip(),
        category=category.strip() or "General",
        status=normalized_status,
        featured_image_url=(featured_image_url or "").strip() or None,
        created_at=now,
        updated_at=now,
        published_at=now if normalized_status == "published" else None,
        admin_id=admin.id,
    )

    try:
        db.session.add(announcement)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return announcement


def update_announcement(
    announcement: Announcement,
    *,
    title: str,
    content: str,
    category: str,
    status: str,
    featured_image_url: str | None = None,
) -> Announcement:
    """Update an existing announcement and manage its publication timestamps."""
    previous_status = announcement.status
    normalized_status = status.strip().lower()
    cleaned_title = title.strip()

    if cleaned_title != announcement.title:
        announcement.slug = generate_unique_slug(
            Announcement, cleaned_title, exclude_id=announcement.id
        )

    announcement.title = cleaned_title
    announcement.content = content.strip()
    announcement.category = category.strip() or "General"
    announcement.status = normalized_status
    announcement.featured_image_url = (featured_image_url or "").strip() or None
    announcement.updated_at = utcnow()

    if normalized_status == "published" and (
        previous_status != "published" or announcement.published_at is None
    ):
        announcement.published_at = utcnow()
    elif normalized_status == "draft":
        announcement.published_at = None

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return announcement


def delete_announcement(announcement: Announcement) -> None:
    """Delete an announcement permanently from the database."""
    try:
        db.session.delete(announcement)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise


def get_dashboard_stats() -> dict[str, int]:
    """Compute summary metrics for the administration dashboard."""
    total_announcements = db.session.query(func.count(Announcement.id)).scalar() or 0
    published_announcements = (
        db.session.query(func.count(Announcement.id))
        .filter(Announcement.status == "published")
        .scalar()
        or 0
    )
    draft_announcements = (
        db.session.query(func.count(Announcement.id))
        .filter(Announcement.status == "draft")
        .scalar()
        or 0
    )
    total_departments = db.session.query(func.count(Department.id)).scalar() or 0

    return {
        "total_announcements": total_announcements,
        "published_announcements": published_announcements,
        "draft_announcements": draft_announcements,
        "total_departments": total_departments,
    }
