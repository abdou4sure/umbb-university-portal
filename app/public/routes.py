"""Public routes for UMBB homepage, departments, and published announcements."""

from flask import abort, current_app, jsonify, render_template, request
from sqlalchemy import or_, text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Announcement, Department
from app.models.announcement import ANNOUNCEMENT_CATEGORIES
from app.public import public_bp


@public_bp.route("/")
def home():
    """Render the UMBB homepage with recent published announcements and departments."""
    recent_announcements = (
        Announcement.query.filter_by(status="published")
        .order_by(Announcement.published_at.desc(), Announcement.created_at.desc())
        .limit(3)
        .all()
    )
    departments_preview = (
        Department.query.order_by(Department.name.asc()).limit(6).all()
    )
    total_departments = Department.query.count()
    total_published = Announcement.query.filter_by(status="published").count()

    return render_template(
        "public/home.html",
        recent_announcements=recent_announcements,
        departments_preview=departments_preview,
        total_departments=total_departments,
        total_published=total_published,
    )


@public_bp.route("/departments")
def departments():
    """Display all university departments stored in PostgreSQL."""
    all_departments = Department.query.order_by(Department.name.asc()).all()
    return render_template("public/departments.html", departments=all_departments)


@public_bp.route("/departments/<string:slug>")
def department_detail(slug: str):
    """Display details for a single department by its URL slug."""
    department = Department.query.filter_by(slug=slug).first_or_404()
    return render_template("public/department_detail.html", department=department)


@public_bp.route("/announcements")
def announcements():
    """Display paginated published announcements with optional search and category filter."""
    page = request.args.get("page", 1, type=int)
    selected_category = (request.args.get("category") or "").strip()
    search_query = (request.args.get("q") or "").strip()

    query = Announcement.query.filter_by(status="published")

    if selected_category:
        query = query.filter(Announcement.category == selected_category)

    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                Announcement.title.ilike(pattern),
                Announcement.content.ilike(pattern),
            )
        )

    pagination = query.order_by(
        Announcement.published_at.desc(),
        Announcement.created_at.desc(),
    ).paginate(
        page=page,
        per_page=current_app.config.get("ANNOUNCEMENTS_PER_PAGE", 9),
        error_out=False,
    )

    return render_template(
        "public/announcements.html",
        pagination=pagination,
        announcements=pagination.items,
        categories=ANNOUNCEMENT_CATEGORIES,
        selected_category=selected_category,
        search_query=search_query,
    )


@public_bp.route("/announcements/<string:slug>")
def announcement_detail(slug: str):
    """Display a single published announcement retrieved by slug."""
    announcement = Announcement.query.filter_by(
        slug=slug, status="published"
    ).first_or_404()
    return render_template(
        "public/announcement_detail.html", announcement=announcement
    )


@public_bp.route("/announcements/id/<int:announcement_id>")
def announcement_detail_by_id(announcement_id: int):
    """Display a single published announcement retrieved by numeric ID."""
    announcement = Announcement.query.filter_by(
        id=announcement_id, status="published"
    ).first()
    if announcement is None:
        abort(404)
    return render_template(
        "public/announcement_detail.html", announcement=announcement
    )


@public_bp.route("/health")
def health():
    """Health check endpoint verifying application and database connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except SQLAlchemyError:
        return jsonify({"status": "unhealthy", "database": "error"}), 503
