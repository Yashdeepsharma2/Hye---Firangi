"""Tests for the Phase 02 API and environment configuration."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app


ENV_KEYS = (
    "APP_ENV", "APP_NAME", "MONGO_URI", "BREVO_SMTP_HOST", "BREVO_SMTP_PORT",
    "BREVO_SMTP_USER", "BREVO_SMTP_PASS", "BREVO_SENDER_EMAIL", "GEMINI_API_KEYS",
    "APP_SIGNING_SECRET", "EXPECTED_PKG_NAME", "EXPECTED_CERT_SHA256", "OWNER_EMAIL",
)


@pytest.fixture(autouse=True)
def clean_settings_environment(monkeypatch):
    for name in ENV_KEYS:
        monkeypatch.delenv(name, raising=False)


def production_values():
    return {
        "app_env": "production",
        "mongo_uri": "mongodb://db.example.test:27017/firangi",
        "brevo_smtp_user": "test-smtp-user",
        "brevo_smtp_pass": "test-smtp-password",
        "brevo_sender_email": "sender@example.test",
        "brevo_send_limit_per_hour": 10,
        "brevo_send_limit_per_day": 100,
        "gemini_api_keys": "test-gemini-key",
        "app_signing_secret": "s" * 40,
        "expected_cert_sha256": "ab" * 32,
        "owner_email": "owner@example.test",
    }


def test_development_defaults_and_foundation_route():
    settings = Settings(_env_file=None)
    assert settings.app_name == "Firangi"
    assert settings.brevo_smtp_host == "smtp-relay.brevo.com"
    assert settings.brevo_smtp_port == 587
    assert settings.expected_pkg_name == "com.firangi.agent"
    client = TestClient(create_app(settings))
    assert client.get("/").json() == {"app": "Firangi", "status": "foundation"}
    assert client.get("/docs").status_code == 200


def test_environment_variables_override_defaults(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Firangi Test")
    monkeypatch.setenv("BREVO_SMTP_PORT", "2525")
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017/test")
    settings = Settings(_env_file=None)
    assert settings.app_name == "Firangi Test"
    assert settings.brevo_smtp_port == 2525
    assert settings.mongo_uri.get_secret_value() == "mongodb://localhost:27017/test"


def test_loads_dotenv(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("APP_NAME=Firangi Local\nBREVO_SMTP_PORT=587\n")
    settings = Settings(_env_file=env_file)
    assert settings.app_name == "Firangi Local"


def test_production_requires_explicit_settings_and_long_secret():
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, app_env="production")
    assert "MONGO_URI" in str(error.value)
    assert "APP_SIGNING_SECRET" in str(error.value)
    values = production_values()
    values["app_signing_secret"] = "short"
    with pytest.raises(ValidationError, match="at least 32"):
        Settings(_env_file=None, **values)


def test_valid_production_config_and_no_public_docs_or_secrets(healthy_maintenance_mongo):
    settings = Settings(_env_file=None, **production_values())
    app = create_app(settings)
    app.state.mongo = healthy_maintenance_mongo
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"app": "Firangi", "status": "foundation"}
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
    for secret in ("test-smtp-password", "test-gemini-key", "s" * 40):
        assert secret not in repr(settings)
        assert secret not in response.text


@pytest.mark.parametrize("field,value", [
    ("brevo_smtp_port", 0),
    ("brevo_smtp_port", 65536),
    ("mongo_uri", "https://invalid.test"),
    ("mongo_uri", "mongodb://"),
    ("expected_cert_sha256", "not-a-sha256"),
])
def test_invalid_settings_are_rejected_without_echoing_sensitive_values(field, value):
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, **{field: value})
    assert str(value) not in str(error.value)


def test_cert_digest_normalized():
    settings = Settings(_env_file=None, expected_cert_sha256=":".join(["AB"] * 32))
    assert settings.expected_cert_sha256 == "ab" * 32
