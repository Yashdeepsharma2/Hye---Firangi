"""Regression checks for intentionally unavailable billing/agent/update functionality."""
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app(Settings(_env_file=None)))


@pytest.mark.parametrize("method,path", [
    ("POST", "/billing/orders"), ("POST", "/billing/redeem"),
    ("GET", "/owner/orders"), ("POST", "/owner/orders/example/approve"),
    ("POST", "/owner/orders/example/reject"), ("GET", "/updates/latest"),
])
def test_unimplemented_operations_have_no_route(client, method, path):
    result = client.request(method, path)
    assert result.status_code == 404


@pytest.mark.parametrize("method,path", [("GET", "/plans"), ("GET", "/owner/session"), ("POST", "/agent/chat"), ("POST", "/agent/step")])
def test_existing_protected_endpoints_reject_anonymous_access(client, method, path):
    result = client.request(method, path)
    assert result.status_code == 401
    assert result.headers.get("www-authenticate") == "Bearer"


def test_owner_session_does_not_supply_admin_operations(client):
    result = client.post("/owner/session")
    assert result.status_code == 405
