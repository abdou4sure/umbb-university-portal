"""SQLAlchemy ORM models for the UMBB university portal."""

from app.models.administrator import Administrator
from app.models.announcement import Announcement
from app.models.department import Department

__all__ = ["Administrator", "Department", "Announcement"]
