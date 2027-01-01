"""Change detector for API route review, not an authorization/rate-limit test.

A changed route forces an intentional inventory update; behavioral tests and
edge/deployment review are still required. Built-in docs routes are not APIRoute.
"""
from fastapi.routing import APIRoute

from app.config import Settings
from app.main import create_app

# Every method, path and endpoint binding is reviewed explicitly in
# docs/ROUTE_ABUSE_INVENTORY.md. These labels do not enforce policy.
REVIEWED = {
    ("GET", "/health", "app.routes.health.health"),
    ("GET", "/", "app.main.root"),
    ("GET", "/auth/profile", "app.routes.auth.profile"),
    ("POST", "/auth/signup", "app.routes.auth.signup"),
    ("POST", "/auth/signup/verify", "app.routes.auth.verify_signup"),
    ("POST", "/auth/signup/resend", "app.routes.auth.resend_signup"),
    ("POST", "/auth/login", "app.routes.auth.login"),
    ("POST", "/auth/session/transfer/request", "app.routes.auth.request_transfer"),
    ("POST", "/auth/session/transfer/confirm", "app.routes.auth.confirm_transfer"),
    ("GET", "/auth/session", "app.routes.auth.session_status"),
    ("POST", "/auth/logout", "app.routes.auth.logout"),
    ("POST", "/auth/password/reset/request", "app.routes.auth.request_password_reset"),
    ("POST", "/auth/password/reset/confirm", "app.routes.auth.confirm_password_reset"),
    ("POST", "/auth/owner/login", "app.routes.auth.owner_login"),
    ("POST", "/auth/owner/login/confirm", "app.routes.auth.owner_login_confirm"),
    ("GET", "/owner/session", "app.routes.owner_admin.owner_session"),
    ("POST", "/owner/logout", "app.routes.owner_admin.owner_logout"),
    ("POST", "/integrity/challenge", "app.routes.security_gate.integrity_challenge"),
    ("POST", "/integrity/check", "app.routes.security_gate.integrity_check"),
    ("POST", "/agent/chat", "app.routes.agent_brain.chat"),
    ("POST", "/agent/step", "app.routes.agent_brain.step"),
    ("POST", "/tools/math", "app.routes.math_tools.calculate"),
    ("GET", "/plans", "app.routes.plans.list_plans"),
}


def inventory(app):
    entries = []
    for route in app.routes:
        if isinstance(route, APIRoute):
            endpoint = f"{route.endpoint.__module__}.{route.endpoint.__name__}"
            entries.extend((method, route.path, endpoint) for method in route.methods)
    return entries


def test_every_business_route_has_an_explicit_reviewed_binding():
    settings = Settings(app_env="development", _env_file=None)
    # The copy only exercises create_app's docs-mode branch; it is deliberately
    # not production configuration validation and starts no network services.
    for mode in ("development", "production"):
        app = create_app(settings.model_copy(update={"app_env": mode}))
        actual = inventory(app)
        assert len(actual) == len({(method, path) for method, path, _ in actual}), "ambiguous method/path"
        assert set(actual) == REVIEWED, "review route and update abuse inventory deliberately"


def test_inventory_catches_unknown_route_and_rebinding():
    app = create_app(Settings(app_env="development", _env_file=None))

    @app.get("/new-test-route")
    async def unexpected():
        return None

    assert set(inventory(app)) != REVIEWED
    rebound = set(REVIEWED)
    rebound.remove(("GET", "/health", "app.routes.health.health"))
    rebound.add(("GET", "/health", "another.module.handler"))
    assert set(inventory(create_app(Settings(app_env="development", _env_file=None)))) != rebound
