"""University announcement model."""

from datetime import datetime, timezone

from sqlalchemy.orm import validates

from app.extensions import db

VALID_STATUSES = ("draft", "published")
ANNOUNCEMENT_CATEGORIES = (
    "Academic",
    "Administration",
    "Examinations",
    "Research",
    "Events",
    "Student Life",
    "General",
)


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Announcement(db.Model):
    """Stores university announcements created by administrators."""

    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(230), unique=True, nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(80), nullable=False, default="General", index=True)
    status = db.Column(db.String(20), nullable=False, default="draft", index=True)
    featured_image_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )
    published_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("administrators.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    author = db.relationship("Administrator", back_populates="announcements")

    @validates("status")
    def validate_status(self, key: str, value: str) -> str:
        """Ensure announcement status is restricted to valid workflow states."""
        normalized = (value or "").strip().lower()
        if normalized not in VALID_STATUSES:
            raise ValueError(
                f"Invalid announcement status {value!r}. Expected one of {VALID_STATUSES}."
            )
        return normalized

    @property
    def is_published(self) -> bool:
        return self.status == "published"

    def excerpt(self, max_length: int = 160) -> str:
        """Return a clean plain-text excerpt for cards and previews."""
        collapsed = " ".join((self.content or "").split())
        if len(collapsed) <= max_length:
            return collapsed
        return collapsed[: max_length - 1].rsplit(" ", 1)[0] + "…"

    def __repr__(self) -> str:
        return f"<Announcement id={self.id} slug={self.slug!r} status={self.status!r}>"
