import logging
import os
import secrets
from io import StringIO

import pytest

from app import create_app, validate_postgresql_url
from app.extensions import db, login_manager, migrate
from app.logging_utils import SensitiveLogFilter
from config import EXAMPLE_SECRET_KEY


def test_404_response():
    app = create_app("testing")
    response = app.test_client().get("/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"


def test_500_handler():
    app = create_app("testing")
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/test-error")
    def test_error():
        raise RuntimeError("erro interno controlado")

    response = app.test_client().get("/test-error")
    assert response.status_code == 500
    assert response.get_json()["error"] == "internal_server_error"


def test_create_app():
    app = create_app("testing")
    assert app is not None
    assert set(app.blueprints) == {
        "core",
        "auth",
        "accounts",
        "profiles",
        "companies",
        "services",
        "search",
        "subscriptions",
        "reviews",
        "admin",
        "support",
    }
    assert db is not None
    assert login_manager is not None
    assert migrate is not None


def test_unknown_environment_is_rejected():
    try:
        create_app("unknown")
    except ValueError as error:
        assert "Ambiente Flask desconhecido" in str(error)
    else:
        raise AssertionError("Ambiente desconhecido deveria ser rejeitado")


@pytest.mark.parametrize(
    "secret",
    [
        None,
        "",
        "short",
        EXAMPLE_SECRET_KEY,
        "change-this-secret",
        "dev-secret-key",
        "a" * 32,
        "0123456789" * 4,
    ],
)
def test_production_rejects_invalid_secrets(monkeypatch, secret):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://127.0.0.1/zenvix")
    if secret is not None:
        monkeypatch.setenv("SECRET_KEY", secret)

    with pytest.raises(RuntimeError, match="SECRET_KEY") as error:
        create_app("production")
    assert "change-this" not in str(error.value)
    if secret:
        assert secret not in str(error.value)


def test_production_accepts_valid_secret(monkeypatch):
    secret = "9F!k2L@p7Q#x4M$v8R%t3Y^n6C&w5H*e7R@"
    monkeypatch.setenv("SECRET_KEY", secret)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://127.0.0.1/zenvix")

    app = create_app("production")

    assert app.config["SECRET_KEY"] == secret


def test_production_accepts_random_secret(monkeypatch):
    secret = secrets.token_urlsafe(32)
    monkeypatch.setenv("SECRET_KEY", secret)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://127.0.0.1/zenvix")

    app = create_app("production")

    assert app.config["SECRET_KEY"] == secret


def test_production_requires_postgresql(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "a" * 32)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")
    try:
        create_app("production")
    except RuntimeError as error:
        assert "DATABASE_URL" in str(error)
    else:
        raise AssertionError("Producao com SQLite deveria ser rejeitada")


@pytest.mark.parametrize(
    "database_url",
    [
        None,
        "postgresql://",
        "postgresql:///database",
        "postgresql://user:password@/database",
        "postgresql://user:password@localhost",
        "sqlite:///local.db",
    ],
)
def test_production_rejects_invalid_database_urls(monkeypatch, database_url):
    monkeypatch.setenv("SECRET_KEY", "a" * 32)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    if database_url is not None:
        monkeypatch.setenv("DATABASE_URL", database_url)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app("production")


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql://localhost/zenvix",
        "postgresql://user:password@localhost:5432/zenvix",
        "postgresql+psycopg://user:password@[::1]:5432/zenvix",
    ],
)
def test_postgresql_database_url_structure_is_accepted(database_url):
    assert validate_postgresql_url(database_url) == database_url


def test_session_configuration():
    app = create_app("testing")
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["SESSION_COOKIE_SECURE"] is False


def test_production_session_configuration(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "8v$Q2m!R7x#L4p@T9z%K6n^C3w&Y5h*e7")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://127.0.0.1/zenvix",
    )
    app = create_app("production")
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["SESSION_COOKIE_SECURE"] is True


def test_visual_assets_exist():
    app = create_app("testing")
    logo = os.path.join(app.static_folder, "images", "brand", "logo.png")
    icon = os.path.join(app.static_folder, "images", "brand", "icon.png")
    favicon = os.path.join(app.static_folder, "images", "brand", "favicon.png")
    assert os.path.isfile(logo)
    assert os.path.isfile(icon)
    assert os.path.isfile(favicon)


def test_testing_environment():
    app = create_app("testing")
    assert app.config["TESTING"] is True
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"


def test_development_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    try:
        create_app("development")
    except RuntimeError as error:
        assert "DATABASE_URL" in str(error)
    else:
        raise AssertionError("Desenvolvimento sem DATABASE_URL deveria falhar")


def test_development_rejects_sqlite(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app("development")


def test_testing_requires_explicit_isolated_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="TEST_DATABASE_URL"):
        create_app("testing")


def test_testing_rejects_external_database(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql://user:pass@localhost/test")

    with pytest.raises(RuntimeError, match="sqlite:///:memory:"):
        create_app("testing")


def test_testing_uses_only_in_memory_sqlite():
    app = create_app("testing")

    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"


def test_testing_ignores_external_database_url(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://127.0.0.1:1/not_used_by_testing",
    )
    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite:///:memory:")

    app = create_app("testing")

    assert app.config["TESTING"] is True
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"


def test_app_instances_keep_environment_specific_configuration(monkeypatch):
    database_url = "postgresql+psycopg://127.0.0.1:1/controlled_database"
    monkeypatch.setenv("DATABASE_URL", database_url)

    development_app = create_app("development")
    assert development_app.config["DEBUG"] is True
    assert development_app.config["SQLALCHEMY_DATABASE_URI"] == database_url

    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    testing_app = create_app("testing")
    assert testing_app.config["TESTING"] is True
    assert testing_app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"

    monkeypatch.setenv("SECRET_KEY", secrets.token_urlsafe(48))
    production_app = create_app("production")
    assert production_app.config["DEBUG"] is False
    assert production_app.config["SESSION_COOKIE_SECURE"] is True
    assert production_app.config["SQLALCHEMY_DATABASE_URI"] == database_url


def test_internal_error_log_redacts_secrets(monkeypatch, caplog):
    secret = "s" * 40
    database_url = "postgresql://dbuser:dbpassword@db.example/zenvix"
    monkeypatch.setenv("SECRET_KEY", secret)
    monkeypatch.setenv("DATABASE_URL", database_url)
    app = create_app("testing")
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/secret-error")
    def secret_error():
        raise RuntimeError(f"SECRET_KEY={secret} DATABASE_URL={database_url}")

    with caplog.at_level("ERROR"):
        response = app.test_client().get("/secret-error")

    assert response.status_code == 500
    assert secret not in caplog.text
    assert "dbpassword" not in caplog.text
    assert "[REDACTED]" in caplog.text


@pytest.mark.parametrize("chain_type", ["cause", "context"])
def test_internal_error_log_redacts_chained_exceptions(
    monkeypatch, caplog, chain_type
):
    secret = "chain-secret-value"
    monkeypatch.setenv("SECRET_KEY", secret)
    app = create_app("testing")
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get(f"/chained-{chain_type}")
    def chained_error():
        try:
            raise ValueError(f"token={secret}")
        except ValueError as inner:
            if chain_type == "cause":
                raise RuntimeError(f"password={secret}") from inner
            raise RuntimeError(f"password={secret}")

    with caplog.at_level("ERROR"):
        response = app.test_client().get(f"/chained-{chain_type}")

    assert response.status_code == 500
    assert secret not in caplog.text
    assert "ValueError" in caplog.text
    assert "RuntimeError" in caplog.text


def test_log_filter_sanitizes_multiple_handlers_and_preserves_traceback():
    logger = logging.getLogger("zenvix-test-multiple-handlers")
    logger.handlers.clear()
    logger.filters.clear()
    logger.propagate = False
    logger.setLevel(logging.ERROR)
    first_stream = StringIO()
    second_stream = StringIO()
    first_handler = logging.StreamHandler(first_stream)
    second_handler = logging.StreamHandler(second_stream)
    logger.addHandler(first_handler)
    logger.addHandler(second_handler)
    logger.addFilter(SensitiveLogFilter())

    secret = "handler-secret-value"
    try:
        try:
            raise RuntimeError(f"secret_key={secret}")
        except RuntimeError:
            logger.error("diagnostic token=%s", secret, exc_info=True)
    finally:
        logger.removeHandler(first_handler)
        logger.removeHandler(second_handler)
        logger.filters.clear()
        logger.handlers.clear()

    first_output = first_stream.getvalue()
    second_output = second_stream.getvalue()
    for output in (first_output, second_output):
        assert secret not in output
        assert "[REDACTED]" in output
        assert "RuntimeError" in output
        assert "Traceback" in output


def test_index_route():
    app = create_app("testing")

    response = app.test_client().get("/")

    assert response.status_code == 200
    assert b"Zenvix Connect" in response.data
    assert b"Encontrar profissionais" in response.data
    assert b"Encontrar empresas" in response.data
    assert b"Como funciona" in response.data
    assert b'name="q"' in response.data
    assert b"A pesquisa est\xc3\xa1 preparada" in response.data
    assert b"images/brand/icon.png" not in response.data
    assert b"blueprint-panel" in response.data
    assert b"images/brand/logo.png" in response.data
    assert b"images/brand/favicon.png" in response.data


def test_search_page_links_and_empty_catalog():
    app = create_app("testing")
    client = app.test_client()

    response = client.get("/buscar?q=pintura&localizacao=Curitiba")

    assert response.status_code == 200
    assert b"pintura" in response.data
    assert b"Curitiba" in response.data
    assert b"cat\xc3\xa1logo de profissionais e empresas" in response.data
    assert b"nenhum resultado" in response.data.lower()


def test_search_navigation_without_query_shows_prompt():
    app = create_app("testing")

    response = app.test_client().get("/buscar?tipo=profissional")

    assert response.status_code == 200
    assert b"O que voc\xc3\xaa est\xc3\xa1 procurando?" in response.data


def test_category_search_destinations():
    app = create_app("testing")
    client = app.test_client()
    categories = (
        "alvenaria",
        "eletrica",
        "hidraulica",
        "pintura",
        "acabamentos",
        "reformas",
    )

    for category in categories:
        response = client.get(f"/buscar?categoria={category}")
        assert response.status_code == 200
        assert b"Cat\xc3\xa1logo indispon\xc3\xadvel" in response.data


def test_search_rejects_invalid_input():
    app = create_app("testing")
    client = app.test_client()

    assert client.get("/buscar?q=x").status_code == 400
    assert client.get("/buscar?q=pintura&tipo=desconhecido").status_code == 400
    assert client.get("/buscar?q=pintura&categoria=invalida").status_code == 400
    assert client.get("/buscar?q=pintura&localizacao=" + "a" * 81).status_code == 400


def test_search_rejects_invalid_category_without_query():
    app = create_app("testing")
    client = app.test_client()

    assert client.get("/buscar?categoria=invalida").status_code == 400
    assert client.get("/buscar?categoria=invalida&q=").status_code == 400
    assert (
        client.get("/buscar?categoria=invalida&tipo=desconhecido").status_code
        == 400
    )


def test_brand_assets_are_served():
    app = create_app("testing")
    client = app.test_client()

    for asset in ("logo.png", "icon.png", "favicon.png"):
        response = client.get(f"/static/images/brand/{asset}")
        assert response.status_code == 200
        assert response.mimetype == "image/png"


def test_health_route():
    app = create_app("testing")

    response = app.test_client().get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
