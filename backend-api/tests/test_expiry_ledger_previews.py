"""Tests use fabricated values; nothing here enables billing or admin access."""
from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from app.services.expiry_preview import ExpiryPreview, compare_expiry
from app.services.ledger_preview import ExampleRow, ExampleStatus, filter_examples, summarize_examples


NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)


def test_expiry_exact_boundaries_and_year_transition():
    assert compare_expiry(NOW, NOW, 7) is ExpiryPreview.EXPIRED
    assert compare_expiry(NOW - timedelta(microseconds=1), NOW, 7) is ExpiryPreview.EXPIRED
    assert compare_expiry(NOW + timedelta(days=7), NOW, 7) is ExpiryPreview.REMINDER_WINDOW
    assert compare_expiry(NOW + timedelta(days=7, microseconds=1), NOW, 7) is ExpiryPreview.ACTIVE
    assert compare_expiry(datetime(2027, 1, 1, tzinfo=timezone.utc), NOW, 7) is ExpiryPreview.REMINDER_WINDOW


@pytest.mark.parametrize("expiry,now,window", [
    (None, NOW, 7), (NOW.replace(tzinfo=None), NOW, 7), (NOW, None, 7),
    (NOW, NOW.replace(tzinfo=None), 7), (NOW.astimezone(timezone(timedelta(hours=5, minutes=30))), NOW, 7),
    (NOW, NOW, True), (NOW, NOW, 0), (NOW, NOW, 31), (NOW, NOW, "7"),
])
def test_expiry_unknown_inputs(expiry, now, window):
    assert compare_expiry(expiry, now, window) is ExpiryPreview.UNKNOWN


def test_expiry_extreme_utc_datetimes_do_not_overflow():
    assert compare_expiry(datetime.max.replace(tzinfo=timezone.utc), datetime.min.replace(tzinfo=timezone.utc), 30) is ExpiryPreview.ACTIVE


def test_synthetic_summary_filter_and_unknown_cost():
    rows = (ExampleRow(ExampleStatus.PENDING, 1000), ExampleRow(ExampleStatus.APPROVED, 2000),
            ExampleRow(ExampleStatus.REDEEMED, 4000), ExampleRow(ExampleStatus.REJECTED, 6000))
    result = summarize_examples(rows, supplied_cost_paise=None)
    assert (result.pending_count, result.approved_count, result.rejected_count, result.redeemed_count) == (1, 1, 1, 1)
    assert result.approved_amount_paise == 6000
    assert result.less_supplied_cost_paise is None
    assert summarize_examples(rows, supplied_cost_paise=7000).less_supplied_cost_paise == -1000
    assert filter_examples(rows, ExampleStatus.PENDING) == (rows[0],)
    assert filter_examples(rows, "pending") is None
    assert filter_examples(list(rows), ExampleStatus.PENDING) is None
    assert summarize_examples((), supplied_cost_paise=0).approved_amount_paise == 0


@pytest.mark.parametrize("status,amount", [("approved", 1), (None, 1), (ExampleStatus.PENDING, True),
                                           (ExampleStatus.PENDING, -1), (ExampleStatus.PENDING, 10_000_001)])
def test_synthetic_rows_are_bounded_and_typed(status, amount):
    with pytest.raises(ValueError):
        ExampleRow(status, amount)


def test_synthetic_summary_rejects_invalid_collections_and_costs():
    row = ExampleRow(ExampleStatus.PENDING, 10)
    for rows in ([row], (row,) * 1001, (row, object()), None):
        assert summarize_examples(rows, supplied_cost_paise=0) is None
        assert filter_examples(rows, ExampleStatus.PENDING) is None
    for cost in (True, -1, 1.0, 10_000_000_001):
        assert summarize_examples((row,), supplied_cost_paise=cost) is None


def test_unusable_timezone_fails_closed():
    class BrokenTimezone(tzinfo):
        def utcoffset(self, dt):
            raise RuntimeError("bad timezone")
    assert compare_expiry(datetime(2026, 1, 1, tzinfo=BrokenTimezone()), NOW, 7) is ExpiryPreview.UNKNOWN


def test_owner_router_only_has_session_and_logout():
    from app.config import Settings
    from app.main import create_app

    routes = [(route.path, route.methods) for route in create_app(Settings()).routes
              if getattr(route, "path", "").startswith("/owner")]
    assert routes == [("/owner/session", {"GET"}), ("/owner/logout", {"POST"})]
