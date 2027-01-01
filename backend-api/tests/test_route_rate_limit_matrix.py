"""Synthetic HTTP denial matrix for current routes, not an edge/flood test."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.active_session import require_active_session
from app.core.rate_limiter import Decision
from app.main import create_app

EMAIL = "synthetic@example.com"
PASSWORD = "synthetic-password-only"
BASE = {"email": EMAIL, "password": PASSWORD}
OTP = "123456"
EVIDENCE = {
    "nonce": "a" * 43, "package_name": "com.example.test", "version_code": 1,
    "apk_sha256": "a" * 64, "cert_sha256": "b" * 64, "dex_sha256": "c" * 64,
    "debuggable": False, "debugger_detected": False,
    "instrumentation_detected": False, "native_available": True,
}

# Exact input/route combinations explicitly cover current per-route decisions.
# Transfer/owner second limits only run after synthetic authentication succeeds.
CASES = [
    ("POST", "/auth/signup", {**BASE, "name": "Test", "age": 25, "mobile": "+919876543210"}, ["otp_send"]),
    ("POST", "/auth/signup/verify", {"email": EMAIL, "otp": OTP}, ["otp_verify"]),
    ("POST", "/auth/signup/resend", {"email": EMAIL}, ["otp_send"]),
    ("POST", "/auth/login", BASE, ["login"]),
    ("POST", "/auth/session/transfer/request", BASE, ["login"]),
    ("POST", "/auth/session/transfer/request", BASE, ["login", "otp_send"]),
    ("POST", "/auth/session/transfer/confirm", {**BASE, "otp": OTP}, ["login"]),
    ("POST", "/auth/session/transfer/confirm", {**BASE, "otp": OTP}, ["login", "otp_verify"]),
    ("POST", "/auth/password/reset/request", {"email": EMAIL}, ["otp_send"]),
    ("POST", "/auth/password/reset/confirm", {"email": EMAIL, "otp": OTP, "new_password": PASSWORD}, ["otp_verify"]),
    ("POST", "/auth/owner/login", BASE, ["owner_login"]),
    ("POST", "/auth/owner/login", BASE, ["owner_login", "otp_send"]),
    ("POST", "/auth/owner/login/confirm", {**BASE, "otp": OTP}, ["owner_login"]),
    ("POST", "/auth/owner/login/confirm", {**BASE, "otp": OTP}, ["owner_login", "otp_verify"]),
    ("GET", "/auth/profile", None, ["profile"]),
    ("POST", "/integrity/challenge", None, ["integrity_challenge"]),
    ("POST", "/integrity/check", EVIDENCE, ["integrity_check"]),
    ("POST", "/agent/chat", None, ["agent"]),
    ("POST", "/agent/step", None, ["agent"]),
    ("POST", "/tools/math", {"kind": "arithmetic", "expression": "1+1", "language": "en"}, ["math"]),
    ("GET", "/plans", None, ["catalog"]),
]


@pytest.mark.parametrize("method,path,payload,expected", CASES)
@pytest.mark.parametrize("deny_mode", ["denied", "unavailable"])
def test_route_limit_stops_sensitive_work(method, path, payload, expected, deny_mode):
    calls = []
    authentication_calls = []

    class Limiter:
        async def check(self, action, *, ip, email):
            calls.append((action, ip, email))
            assert action == expected[len(calls) - 1]
            if len(calls) < len(expected):
                return Decision(True)
            if deny_mode == "unavailable":
                from app.core.rate_limiter import RateLimitUnavailable
                raise RateLimitUnavailable("synthetic secret")
            return Decision(False, 17)

    class Authenticator:
        async def authenticate(self, *args, **kwargs):
            authentication_calls.append(True)
            return SimpleNamespace(email=EMAIL, email_2fa_enabled=True)

    app = create_app(Settings(app_env="development", _env_file=None))
    app.state.rate_limiter = Limiter()
    app.state.login_service = Authenticator()
    app.state.owner_login = Authenticator()
    app.state.session_transfer = object()
    app.dependency_overrides[require_active_session] = lambda: SimpleNamespace(email=EMAIL)
    client = TestClient(app, raise_server_exceptions=False)
    response = client.request(method, path, **({"json": payload} if payload is not None else {}))
    assert response.status_code == (429 if deny_mode == "denied" else 503)
    assert response.json()["error"]["code"] == ("RATE_LIMITED" if deny_mode == "denied" else "RATE_LIMIT_UNAVAILABLE")
    assert response.headers["cache-control"] == "no-store"
    if deny_mode == "denied":
        assert response.headers["retry-after"] == "17"
    assert "synthetic secret" not in response.text
    assert [entry[0] for entry in calls] == expected
    assert all(ip == "testclient" and email == EMAIL for _, ip, email in calls)
    assert len(authentication_calls) == (1 if len(expected) == 2 else 0)


# These are reviewed exceptions, not claims that they are protected at the edge.
# Session verification and database-backed health can still be expensive.
NO_ROUTE_BUCKET = {
    ("GET", "/"), ("GET", "/health"), ("GET", "/auth/session"),
    ("POST", "/auth/logout"), ("GET", "/owner/session"), ("POST", "/owner/logout"),
}


def test_current_route_matrix_has_no_implicit_or_unreviewed_exceptions():
    from fastapi.routing import APIRoute

    app = create_app(Settings(app_env="development", _env_file=None))
    actual = {(method, route.path) for route in app.routes if isinstance(route, APIRoute)
              for method in route.methods}
    covered = {(method, path) for method, path, _, _ in CASES}
    assert not covered & NO_ROUTE_BUCKET
    assert actual == covered | NO_ROUTE_BUCKET, "Review new route, guards and explicit exception"


def test_validation_and_auth_can_reject_before_a_route_bucket():
    # This test intentionally records an existing gap, not a protection claim.
    class MustNotBeCalled:
        async def check(self, *args, **kwargs):
            raise AssertionError("Early rejection unexpectedly used the route bucket")

    app = create_app(Settings(app_env="development", _env_file=None))
    app.state.rate_limiter = MustNotBeCalled()
    client = TestClient(app, raise_server_exceptions=False)
    invalid = client.post("/auth/login", json={"email": "invalid", "password": PASSWORD})
    unauthenticated = client.get("/auth/profile")
    assert invalid.status_code == 422
    assert unauthenticated.status_code == 401
