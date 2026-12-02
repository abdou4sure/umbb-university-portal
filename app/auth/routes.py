"""Administrator authentication routes."""

from urllib.parse import urlparse

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_

from app.auth import auth_bp
from app.forms import LoginForm
from app.models import Administrator


def _is_safe_next_url(target: str | None) -> bool:
    """Prevent open redirects by allowing only local relative paths."""
    if not target or not target.startswith("/") or target.startswith("//"):
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == ""


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an administrator and start a Flask-Login session."""
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data.strip()
        admin = Administrator.query.filter(
            or_(
                Administrator.username == identifier,
                Administrator.email == identifier.lower(),
            )
        ).first()

        if admin and admin.is_active and admin.check_password(form.password.data):
            login_user(admin, remember=form.remember_me.data)
            flash(f"Welcome back, {admin.username}.", "success")
            next_url = request.args.get("next")
            if _is_safe_next_url(next_url):
                return redirect(next_url)
            return redirect(url_for("admin.dashboard"))

        flash("Invalid credentials or inactive administrator account.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """End the current administrator session."""
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("public.home"))
