"""Authentication blueprint for administrator sign-in and sign-out."""

from flask import Blueprint

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

from app.auth import routes  # noqa: E402, F401
