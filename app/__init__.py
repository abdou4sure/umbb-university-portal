"""Flask Application Factory and CLI command registration."""

import os
from datetime import datetime, timezone

import click
from flask import Flask, render_template

from app.extensions import csrf, db, login_manager, migrate
from config import CONFIG_MAP


def create_app(config_name: str | None = None, config_overrides: dict | None = None) -> Flask:
    """Create and configure a Flask application instance."""
    app = Flask(__name__)

    selected_name = (
        config_name
        or os.environ.get("APP_CONFIG")
        or ("production" if os.environ.get("FLASK_ENV") == "production" else "development")
    )
    config_cls = CONFIG_MAP.get(selected_name)
    if config_cls is None:
        raise ValueError(f"Unknown configuration name: {selected_name!r}")

    app.config.from_object(config_cls)
    if config_overrides:
        app.config.update(config_overrides)

    if selected_name != "testing" and not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(
            "SQLALCHEMY_DATABASE_URI is not configured. Set DATABASE_URL in your environment or .env file."
        )

    if (
        selected_name == "production"
        and app.config.get("SECRET_KEY") == app.config.get("DEFAULT_INSECURE_SECRET")
    ):
        app.logger.warning(
            "SECRET_KEY is using the default fallback value. Set a strong SECRET_KEY in production."
        )

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models so Alembic/Flask-Migrate detects all tables
    from app import models  # noqa: F401
    from app.models import Administrator

    @login_manager.user_loader
    def load_user(user_id: str) -> Administrator | None:
        try:
            parsed_id = int(user_id)
        except (TypeError, ValueError):
            return None
        admin = db.session.get(Administrator, parsed_id)
        if admin and admin.is_active:
            return admin
        return None

    # Register blueprints
    from app.admin import admin_bp
    from app.auth import auth_bp
    from app.public import public_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    # Template globals
    @app.context_processor
    def inject_university_context():
        return {
            "university_name": app.config["UNIVERSITY_NAME"],
            "university_short_name": app.config["UNIVERSITY_SHORT_NAME"],
            "university_location": app.config["UNIVERSITY_LOCATION"],
            "current_year": datetime.now(timezone.utc).year,
        }

    # Error handlers
    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    # CLI commands
    _register_cli_commands(app)

    return app


def _register_cli_commands(app: Flask) -> None:
    """Register safe administrative and seeding CLI commands."""

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True, help="Administrator username.")
    @click.option("--email", prompt=True, help="Administrator email address.")
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Administrator password.",
    )
    def create_admin_cmd(username: str, email: str, password: str) -> None:
        """Create an administrator account interactively or via options."""
        from app.models import Administrator

        cleaned_username = username.strip()
        cleaned_email = email.strip().lower()
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters long.")

        existing = Administrator.query.filter(
            (Administrator.username == cleaned_username)
            | (Administrator.email == cleaned_email)
        ).first()
        if existing:
            raise click.ClickException(
                "An administrator with that username or email already exists."
            )

        admin = Administrator(username=cleaned_username, email=cleaned_email)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Created administrator '{cleaned_username}'.")

    @app.cli.command("bootstrap-admin")
    def bootstrap_admin_cmd() -> None:
        """Idempotently create the initial administrator from environment variables."""
        from app.models import Administrator

        if Administrator.query.first() is not None:
            click.echo("Administrator already exists; skipping bootstrap.")
            return

        username = (os.environ.get("ADMIN_USERNAME") or "").strip()
        email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD") or ""

        if not username or not email or not password:
            click.echo(
                "ADMIN_USERNAME, ADMIN_EMAIL, or ADMIN_PASSWORD not set; skipping bootstrap."
            )
            return

        if len(password) < 8:
            raise click.ClickException(
                "ADMIN_PASSWORD must be at least 8 characters long."
            )

        admin = Administrator(username=username, email=email)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Bootstrapped initial administrator '{username}'.")

    @app.cli.command("seed-demo")
    def seed_demo_cmd() -> None:
        """Seed sample demonstration departments and announcements idempotently."""
        from scripts.seed_data import seed_demo_data

        summary = seed_demo_data()
        click.echo(
            f"Demo seed complete: {summary['departments_created']} departments added, "
            f"{summary['announcements_created']} announcements added."
        )
