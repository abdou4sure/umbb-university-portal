"""Application configuration classes for development, testing, and production."""

import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def normalize_database_url(database_url: str | None) -> str | None:
    """Normalize PostgreSQL URLs for SQLAlchemy 2 with psycopg v3."""
    if not database_url:
        return None
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Shared defaults across all environments."""

    UNIVERSITY_NAME = "UMBB – Université M’Hamed Bougara de Boumerdès"
    UNIVERSITY_SHORT_NAME = "UMBB"
    UNIVERSITY_LOCATION = "Boumerdès, Algeria"

    DEFAULT_INSECURE_SECRET = "dev-only-insecure-key-change-me"
    SECRET_KEY = os.environ.get("SECRET_KEY", DEFAULT_INSECURE_SECRET)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    WTF_CSRF_ENABLED = True
    REMEMBER_COOKIE_DURATION = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), default=False)

    ANNOUNCEMENTS_PER_PAGE = 9


class DevelopmentConfig(BaseConfig):
    """Local development configuration (uses PostgreSQL DATABASE_URL)."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get("DATABASE_URL"))


class TestingConfig(BaseConfig):
    """Isolated automated test configuration."""

    TESTING = True
    WTF_CSRF_ENABLED = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}
    SESSION_COOKIE_SECURE = False


class ProductionConfig(BaseConfig):
    """Production configuration for Docker (VM) and Render PaaS."""

    DEBUG = False
    TESTING = False
    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get("DATABASE_URL"))
    SESSION_COOKIE_SECURE = _as_bool(
        os.environ.get("SESSION_COOKIE_SECURE"),
        default=bool(os.environ.get("RENDER")),
    )


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
