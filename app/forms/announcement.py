"""Announcement CRUD and CSRF action forms."""

from urllib.parse import urlparse

from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from app.models.announcement import ANNOUNCEMENT_CATEGORIES


def validate_safe_image_url(form, field) -> None:
    """Allow only http(s) URLs or local /static/ image paths."""
    raw = (field.data or "").strip()
    if not raw:
        return
    if raw.startswith("/static/"):
        return
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValidationError(
            "Enter a valid http(s) image URL or a local /static/... path."
        )


class AnnouncementForm(FlaskForm):
    """Form for creating and editing university announcements."""

    title = StringField(
        "Title",
        validators=[
            DataRequired(message="An announcement title is required."),
            Length(min=4, max=200, message="Title must be between 4 and 200 characters."),
        ],
    )
    category = SelectField(
        "Category",
        choices=[(cat, cat) for cat in ANNOUNCEMENT_CATEGORIES],
        validators=[DataRequired()],
    )
    status = SelectField(
        "Publication Status",
        choices=[("draft", "Draft (Hidden from public)"), ("published", "Published (Visible publicly)")],
        validators=[DataRequired()],
    )
    featured_image_url = StringField(
        "Featured Image URL (Optional)",
        validators=[Optional(), Length(max=500), validate_safe_image_url],
    )
    content = TextAreaField(
        "Announcement Content",
        validators=[
            DataRequired(message="Announcement content cannot be empty."),
            Length(min=10, message="Content must be at least 10 characters long."),
        ],
    )
    submit = SubmitField("Save Announcement")


class DeleteActionForm(FlaskForm):
    """CSRF-protected empty form for destructive POST actions."""

    submit = SubmitField("Delete")
