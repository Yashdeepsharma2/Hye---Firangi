"""Example calculations never grant access or represent a payment in the running app.

These tests assert the current disabled boundary, not the safety of future billing.
"""
import ast
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.core.active_session import require_active_session
from app.main import create_app
from app.services.billing_preview import QuotaEstimate, QuotaLimits, QuotaPreviewResult, QuotaUsage, preview_quota
from app.services.ledger_preview import ExampleRow, ExampleStatus, summarize_examples
from test_active_session import active_record
from test_session_transfer import FakeLimiter
from test_user_profile import principal


def test_preview_calculations_remain_disconnected_from_runtime_modules():
    root = Path(__file__).resolve().parents[1] / "app"
    examples = {"billing_preview", "ledger_preview", "activation_token_preview", "expiry_preview"}
    for path in root.rglob("*.py"):
        if path.stem in examples:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                parts = (node.module or "").split(".")
                names = {alias.name for alias in node.names}
                assert not (examples & (set(parts) | names)), str(path)
            elif isinstance(node, ast.Import):
                assert not any(examples & set(alias.name.split(".")) for alias in node.names), str(path)
    # Static imports are a narrow regression guard, not proof against dynamic imports.


def test_claimed_example_results_cannot_authorize_agent_or_create_payment():
    within = preview_quota(QuotaLimits(5, 10, 10, 3), QuotaUsage(0, 0, 0),
                           QuotaEstimate(1, 1, 1, 1), same_period=True)
    summary = summarize_examples((ExampleRow(ExampleStatus.APPROVED, 100),), supplied_cost_paise=0)
    assert within is QuotaPreviewResult.WITHIN_ESTIMATE and summary.approved_amount_paise == 100
    app = create_app(Settings(_env_file=None))
    app.dependency_overrides[require_active_session] = lambda: principal(active_record())
    app.state.rate_limiter = FakeLimiter()
    client = TestClient(app, client=("127.0.0.1", 1))
    payload = {"quota_preview": within.value, "approved_amount_paise": summary.approved_amount_paise,
               "order_status": "redeemed", "payment_verified": True, "owner": True}
    for path in ("/agent/chat", "/agent/step"):
        result = client.post(path, json=payload)
        assert result.status_code == 503 and result.json()["error"]["code"] == "AGENT_GUARDS_UNAVAILABLE"
        assert result.headers["cache-control"] == "no-store"
    for path in ("/billing/orders", "/billing/redeem", "/owner/orders/example/approve"):
        assert client.post(path, json=payload).status_code == 404
