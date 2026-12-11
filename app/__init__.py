import os
from urllib.parse import unquote, urlsplit

from flask import Flask

from app.extensions import db, login_manager, migrate
from app.logging_utils import (
    format_exception_without_secrets,
    install_sensitive_log_filter,
)
from config import config_by_name, validate_production_secret

POSTGRESQL_SCHEMES = frozenset(
    {
        "postgres://",
        "postgresql://",
        "postgres+psycopg://",
        "postgresql+psycopg://",
    }
)


def validate_postgresql_url(database_url: str | None, variable_name="DATABASE_URL"):
    """Validate PostgreSQL URL structure without contacting the server."""

    if not database_url:
        raise RuntimeError(f"{variable_name} deve ser uma URL PostgreSQL valida")

    parsed = urlsplit(database_url)
    scheme = f"{parsed.scheme.lower()}://"
    try:
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as error:
        raise RuntimeError(
            f"{variable_name} deve ser uma URL PostgreSQL valida"
        ) from error

    database_name = unquote(parsed.path.removeprefix("/"))
    if (
        scheme not in POSTGRESQL_SCHEMES
        or not hostname
        or any(character.isspace() for character in hostname)
        or not database_name
        or database_name in {".", ".."}
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise RuntimeError(f"{variable_name} deve ser uma URL PostgreSQL valida")

    return database_url


def create_app(config_name=None):
    app = Flask(__name__)
    install_sensitive_log_filter(app.logger)

    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    if config_name not in config_by_name:
        raise ValueError(f"Ambiente Flask desconhecido: {config_name}")

    app.config.from_object(config_by_name[config_name])

    secret_key = os.getenv("SECRET_KEY")
    if secret_key is not None:
        app.config["SECRET_KEY"] = secret_key

    if config_name == "testing":
        database_url = os.getenv("TEST_DATABASE_URL")
        if database_url != "sqlite:///:memory:":
            raise RuntimeError(
                "O ambiente testing exige TEST_DATABASE_URL=sqlite:///:memory: "
                "para manter o banco isolado"
            )
        app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    else:
        database_url = os.getenv("DATABASE_URL")
        validate_postgresql_url(database_url, "DATABASE_URL")
        app.config["SQLALCHEMY_DATABASE_URI"] = database_url

    if config_name == "production":
        app.config["SECRET_KEY"] = validate_production_secret(secret_key)

    db.init_app(app)

    from app.accounts import models as _account_models  # noqa: F401

    migrate.init_app(app, db)
    login_manager.init_app(app)

    from app.module_registry import iter_blueprints

    for blueprint in iter_blueprints():
        app.register_blueprint(blueprint)

    @app.errorhandler(404)
    def not_found(error):
        return {"error": "not_found", "message": "Recurso não encontrado"}, 404

    @app.errorhandler(500)
    def internal_server_error(error):
        app.logger.error(format_exception_without_secrets(error))
        return (
            {
                "error": "internal_server_error",
                "message": "Erro interno do servidor",
            },
            500,
        )

    return app
