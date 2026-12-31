"""Budget contract tests with fakes. Live Mongo checks are separate."""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from aiosmtplib.errors import SMTPConnectError

from app.config import Settings
from app.core.rate_limiter import Decision
from app.services.brevo_smtp import BrevoMailer, EmailDeliveryQueue, queue_from_settings, render_message
from app.services.mail_budget import MailSendBudget


def run(coroutine):
    return asyncio.run(coroutine)


class Budget:
    def __init__(self, results):
        self.results = iter(results)
        self.calls = 0
    async def acquire(self):
        self.calls += 1
        value = next(self.results)
        if isinstance(value, Exception):
            raise value
        return value


def make_mailer(budget, send):
    return BrevoMailer(username="synthetic", password="synthetic", sender="sender@example.com", budget=budget, send=send)


def test_missing_denied_malformed_or_failed_budget_never_contacts_smtp():
    async def scenario():
        sends = 0
        async def transport(*args, **kwargs):
            nonlocal sends
            sends += 1
            return {}, "ok"
        message = render_message(sender="sender@example.com", recipient="recipient@example.com", template="signup_welcome", values={"name": "Synthetic"})
        for budget in (None, Budget([False]), Budget([1]), Budget([RuntimeError("synthetic private error")])):
            assert await make_mailer(budget, transport).send_once(message, "recipient@example.com", 1) == "failed"
        class Slow:
            async def acquire(self):
                await asyncio.sleep(1)
                return True
        assert await make_mailer(Slow(), transport).send_once(message, "recipient@example.com", 0.01) == "failed"
        assert sends == 0
    run(scenario())


def test_every_retry_needs_a_new_budget_reservation():
    async def scenario():
        calls = 0
        async def transient(*args, **kwargs):
            nonlocal calls
            calls += 1
            raise SMTPConnectError("synthetic")
        budget = Budget([True, False])
        queue = EmailDeliveryQueue(make_mailer(budget, transient), max_attempts=3, retry_delay_seconds=0)
        queue.start()
        try:
            result = await queue.submit(recipient="recipient@example.com", template="signup_welcome", values={"name": "Synthetic"},
                                        expires_at=datetime.now(timezone.utc) + timedelta(seconds=10))
            assert (result.status, result.attempts, calls, budget.calls) == ("failed", 2, 1, 2)
        finally:
            await queue.close()
    run(scenario())


def test_budget_is_sequential_and_denial_does_not_refund():
    async def scenario():
        budget = MailSendBudget(object.__new__(DummyDb), per_hour=3, per_day=7)
        calls = []
        class Store:
            async def hit(self, key, rule):
                calls.append((key, rule.limit, rule.window_seconds))
                return Decision(len(calls) != 2)
        budget._store = Store()
        assert await budget.acquire() is False
        assert [(limit, window) for _, limit, window in calls] == [(3, 3600), (7, 86400)]
        calls.clear()
        class Denied:
            async def hit(self, key, rule):
                calls.append(key)
                return Decision(False)
        budget._store = Denied()
        assert await budget.acquire() is False and len(calls) == 1
    run(scenario())


class DummyCollection:
    def with_options(self, **kwargs): return self


class DummyDb:
    def __getitem__(self, key): return DummyCollection()


def test_configured_mail_requires_shared_db_and_explicit_operator_limits():
    empty = Settings(_env_file=None, brevo_send_limit_per_hour="", brevo_send_limit_per_day="")
    assert queue_from_settings(empty) is None
    configured = Settings(_env_file=None, brevo_smtp_user="synthetic", brevo_smtp_pass="synthetic", brevo_sender_email="sender@example.com")
    with pytest.raises(ValueError): queue_from_settings(configured, db=DummyDb())
    with pytest.raises(ValueError): Settings(_env_file=None, brevo_send_limit_per_hour=11, brevo_send_limit_per_day=10)
    with pytest.raises(ValueError): Settings(_env_file=None, brevo_send_limit_per_hour=True)
    configured = Settings(_env_file=None, brevo_smtp_user="synthetic", brevo_smtp_pass="synthetic", brevo_sender_email="sender@example.com", brevo_send_limit_per_hour=5, brevo_send_limit_per_day=20)
    with pytest.raises(ValueError): queue_from_settings(configured)
    assert queue_from_settings(configured, db=DummyDb()) is not None
