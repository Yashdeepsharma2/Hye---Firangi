"""Synthetic Settings boundary tests; no real environment or service is checked."""
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app


def synthetic_values():
    return {
        "app_env": "production", "plan_catalog_enabled": False,
        "mongo_uri": "mongodb://example.invalid/test",
        "brevo_smtp_user": "synthetic-user", "brevo_smtp_pass": "synthetic-password",
        "brevo_sender_email": "sender@example.invalid", "brevo_send_limit_per_hour": 2,
        "brevo_send_limit_per_day": 5, "gemini_api_keys": "synthetic-model-key",
        "app_signing_secret": "synthetic-only-not-a-real-secret-1234",
        "expected_cert_sha256": "ab" * 32, "owner_email": "owner@example.invalid",
    }


@pytest.mark.parametrize("field", [
    "mongo_uri", "brevo_smtp_user", "brevo_smtp_pass", "brevo_sender_email",
    "brevo_send_limit_per_hour", "brevo_send_limit_per_day", "gemini_api_keys",
    "app_signing_secret", "expected_cert_sha256", "owner_email",
])
def test_production_rejects_each_missing_required_field(monkeypatch, field):
    values = synthetic_values()
    # Explicitly isolate all tested Settings fields from inherited environment.
    for name in values:
        monkeypatch.delenv(name.upper(), raising=False)
    values.pop(field)
    with pytest.raises(ValidationError) as exc:
        Settings(_env_file=None, **values)
    assert field.upper() in str(exc.value)
    assert "synthetic-password" not in str(exc.value)
    assert "synthetic-only-not-a-real-secret-1234" not in str(exc.value)


def test_production_length_budget_digest_and_uri_validation():
    base = synthetic_values()
    for change in (
        {"app_signing_secret": "short"},
        {"brevo_send_limit_per_hour": 6, "brevo_send_limit_per_day": 5},
        {"expected_cert_sha256": "xyz"},
        {"mongo_uri": "not-a-mongo-uri"},
    ):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, **(base | change))


def test_synthetic_production_settings_disable_interactive_docs():
    settings = Settings(_env_file=None, **synthetic_values())
    app = create_app(settings)
    assert app.docs_url is None and app.redoc_url is None and app.openapi_url is None
    assert settings.plan_catalog_enabled is False
    # Accepting a shape does not mean credentials, network, origin, DNS, signing
    # identity, actual deployment, key entropy or security policy were verified.
