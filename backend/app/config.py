import os


def normalize_database_url(value: str) -> str:
    """Return a SQLAlchemy URL compatible with the psycopg 3 driver."""
    if value.startswith("postgres://"):
        return "postgresql+psycopg://" + value[len("postgres://"):]
    if value.startswith("postgresql://"):
        return "postgresql+psycopg://" + value[len("postgresql://"):]
    return value


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_origins(name: str) -> list[str]:
    value = os.getenv(name) or ""
    return [origin.strip() for origin in value.split(",") if origin.strip()]


class Config:
    TESTING = False
    SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = _env_flag("SESSION_COOKIE_SECURE")

    # Bearer tokens let mobile clients authenticate without relying on a
    # cookie jar. Tokens are signed with SECRET_KEY and expire after this delay.
    AUTH_TOKEN_MAX_AGE = int(os.getenv("AUTH_TOKEN_MAX_AGE", str(60 * 60 * 24 * 7)))

    # Comma-separated list of browser origins allowed to call the API
    # (for example a Flutter web build). Empty means same-origin only.
    CORS_ORIGINS = _env_origins("CORS_ORIGINS")

    # PostgreSQL is the target SGBD. SQLite keeps local development and the
    # automated test-suite runnable on a machine without a PostgreSQL server.
    SQLALCHEMY_DATABASE_URI = normalize_database_url(
        os.getenv("DATABASE_URL") or "sqlite:///blue_money.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    DEFAULT_CURRENCY_CODE = "XAF"
