"""WTForms form classes for authentication and announcement management."""

from app.forms.announcement import AnnouncementForm, DeleteActionForm
from app.forms.login import LoginForm

__all__ = ["LoginForm", "AnnouncementForm", "DeleteActionForm"]
