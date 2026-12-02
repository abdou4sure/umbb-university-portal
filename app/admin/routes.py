"""Protected administrator dashboard and announcement CRUD routes."""

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from app.admin import admin_bp
from app.extensions import db, login_manager
from app.forms import AnnouncementForm, DeleteActionForm
from app.models import Announcement
from app.models.announcement import ANNOUNCEMENT_CATEGORIES, VALID_STATUSES
from app.services.announcement_service import (
    create_announcement,
    delete_announcement,
    get_dashboard_stats,
    update_announcement,
)


@admin_bp.before_request
def require_active_admin():
    """Enforce authentication and active status across every admin endpoint."""
    if not current_user.is_authenticated or not current_user.is_active:
        return login_manager.unauthorized()
    return None


@admin_bp.route("/")
@login_required
def dashboard():
    """Render administration overview with counts and recent activity."""
    stats = get_dashboard_stats()
    recent_announcements = (
        Announcement.query.order_by(Announcement.updated_at.desc()).limit(6).all()
    )
    delete_form = DeleteActionForm()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_announcements=recent_announcements,
        delete_form=delete_form,
    )


@admin_bp.route("/announcements")
@login_required
def announcements():
    """List all announcements (published and draft) for administration."""
    status_filter = (request.args.get("status") or "").strip().lower()
    category_filter = (request.args.get("category") or "").strip()

    query = Announcement.query
    if status_filter in VALID_STATUSES:
        query = query.filter(Announcement.status == status_filter)
    if category_filter:
        query = query.filter(Announcement.category == category_filter)

    items = query.order_by(Announcement.updated_at.desc()).all()
    delete_form = DeleteActionForm()

    return render_template(
        "admin/announcements.html",
        announcements=items,
        delete_form=delete_form,
        status_filter=status_filter,
        category_filter=category_filter,
        categories=ANNOUNCEMENT_CATEGORIES,
    )


@admin_bp.route("/announcements/create", methods=["GET", "POST"])
@login_required
def create_announcement_view():
    """Create a new announcement."""
    form = AnnouncementForm()
    if form.validate_on_submit():
        try:
            announcement = create_announcement(
                title=form.title.data,
                content=form.content.data,
                category=form.category.data,
                status=form.status.data,
                featured_image_url=form.featured_image_url.data,
                admin=current_user,
            )
            flash(
                f"Announcement '{announcement.title}' created ({announcement.status}).",
                "success",
            )
            return redirect(url_for("admin.announcements"))
        except (SQLAlchemyError, ValueError) as exc:
            flash(f"Could not create announcement: {exc}", "danger")

    return render_template(
        "admin/announcement_form.html",
        form=form,
        mode="create",
        announcement=None,
    )


@admin_bp.route("/announcements/<int:announcement_id>")
@login_required
def announcement_detail(announcement_id: int):
    """View full details of any announcement (draft or published) in admin."""
    announcement = db.session.get(Announcement, announcement_id)
    if announcement is None:
        return render_template("errors/404.html"), 404
    delete_form = DeleteActionForm()
    return render_template(
        "admin/announcement_detail.html",
        announcement=announcement,
        delete_form=delete_form,
    )


@admin_bp.route("/announcements/<int:announcement_id>/edit", methods=["GET", "POST"])
@login_required
def edit_announcement_view(announcement_id: int):
    """Edit an existing announcement."""
    announcement = db.get_or_404(Announcement, announcement_id)
    form = AnnouncementForm(obj=announcement)

    if form.validate_on_submit():
        try:
            update_announcement(
                announcement,
                title=form.title.data,
                content=form.content.data,
                category=form.category.data,
                status=form.status.data,
                featured_image_url=form.featured_image_url.data,
            )
            flash(
                f"Announcement '{announcement.title}' updated ({announcement.status}).",
                "success",
            )
            return redirect(url_for("admin.announcements"))
        except (SQLAlchemyError, ValueError) as exc:
            flash(f"Could not update announcement: {exc}", "danger")

    return render_template(
        "admin/announcement_form.html",
        form=form,
        mode="edit",
        announcement=announcement,
    )


@admin_bp.route("/announcements/<int:announcement_id>/delete", methods=["POST"])
@login_required
def delete_announcement_view(announcement_id: int):
    """Delete an announcement via CSRF-protected POST request."""
    announcement = db.get_or_404(Announcement, announcement_id)
    form = DeleteActionForm()
    if not form.validate_on_submit():
        flash("Invalid security token. Deletion cancelled.", "danger")
        return redirect(url_for("admin.announcements"))

    title = announcement.title
    try:
        delete_announcement(announcement)
        flash(f"Announcement '{title}' has been deleted.", "info")
    except SQLAlchemyError:
        flash("A database error occurred while deleting the announcement.", "danger")

    return redirect(url_for("admin.announcements"))
