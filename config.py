import re
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)

MIN_SECRET_KEY_LENGTH = 32
EXAMPLE_SECRET_KEY = "replace-with-a-random-secret-of-at-least-32-characters"
KNOWN_INSECURE_SECRET_KEYS = frozenset(
    {
        "change-this-secret",
        "change-this-in-production",
        "changeme",
        "development-secret",
        "dev-secret-key",
        "example-secret",
        "insecure-secret",
        "placeholder",
        "test-secret-key",
        "your-secret-key",
    }
)
INSECURE_SECRET_MARKERS = (
    "change-this",
    "changeme",
    "development",
    "dev-secret",
    "example",
    "insecure",
    "placeholder",
    "replace-me",
    "replace-with",
    "test-secret",
    "your-secret",
)
COMMON_PREDICTABLE_SECRETS = frozenset(
    {
        "01234567890123456789012345678901",
        "12345678901234567890123456789012",
        "abcdefghijklmnopqrstuvwxyzabcdef",
        "zyxwvutsrqponmlkjihgfedcbazyxwvu",
    }
)


def _is_repeated_pattern(value: str) -> bool:
    """Reject short units repeated enough times to be a trivial secret."""

    for unit_length in range(1, min(8, len(value)) + 1):
        if len(value) % unit_length:
            continue
        repetitions = len(value) // unit_length
        if repetitions >= 3 and value == value[:unit_length] * repetitions:
            return True
    return False


def _is_predictable_secret(value: str) -> bool:
    normalized = value.lower()
    return (
        normalized in COMMON_PREDICTABLE_SECRETS
        or _is_repeated_pattern(normalized)
        or bool(re.fullmatch(r"(?:0123456789)+", normalized))
        or bool(re.fullmatch(r"(?:9876543210)+", normalized))
    )


def validate_production_secret(secret: str | None) -> str:
    """Validate a production secret without including it in an error."""

    normalized = secret.strip().lower() if secret is not None else ""
    is_insecure = (
        not normalized
        or len(secret) < MIN_SECRET_KEY_LENGTH
        or normalized == EXAMPLE_SECRET_KEY
        or normalized in KNOWN_INSECURE_SECRET_KEYS
        or any(marker in normalized for marker in INSECURE_SECRET_MARKERS)
        or _is_predictable_secret(normalized)
    )
    if is_insecure:
        raise RuntimeError(
            "A producao exige SECRET_KEY forte, nao vazia e nao baseada "
            "em valor de exemplo ou desenvolvimento"
        )
    return secret


class BaseConfig:
    SECRET_KEY = None
    SQLALCHEMY_DATABASE_URI = None
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    # Deliberately unset: the test suite must opt into an isolated backend.
    SQLALCHEMY_DATABASE_URI = None


class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
