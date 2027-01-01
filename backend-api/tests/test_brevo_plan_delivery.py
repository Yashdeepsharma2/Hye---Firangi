"""Phase 05: local SMTP/template tests; these do not send real email."""

import asyncio
from functools import partial
from datetime import datetime, timedelta, timezone

import pytest
from aiosmtplib.errors import SMTPConnectError, SMTPNotSupported, SMTPResponseException

from app.config import Settings
from app.services.brevo_smtp import BrevoMailer as RealBrevoMailer, EmailDeliveryQueue, queue_from_settings, render_message


class AllowTestBudget:
    async def acquire(self):
        return True


# Isolated SMTP tests use a fake budget; live Mongo coverage is separate.
BrevoMailer = partial(RealBrevoMailer, budget=AllowTestBudget())


def run(coro):
    return asyncio.run(coro)


def deadline(seconds=60):
    return datetime.now(timezone.utc) + timedelta(seconds=seconds)


SAMPLES = {
    "signup_otp": {"name": "Asha", "otp": "012345", "expires_minutes": 10},
    "password_reset_otp": {"name": "Asha", "otp": "012345", "expires_minutes": 10},
    "session_transfer_otp": {"name": "Asha", "otp": "012345", "expires_minutes": 10},
    "activation_invoice": {"name": "Asha", "plan_name": "Starter", "amount": 20,
                           "order_id": "order-1", "purchased_at": "2026-12-29", "activation_code": "FRG-S20-TEST-TEST"},
    "owner_order_alert": {"buyer_name": "Asha", "buyer_email": "asha@example.com", "mobile": "12345",
                          "plan_name": "Starter", "amount": 20, "utr": "UTR123", "order_id": "order-1",
                          "purchased_at": "2026-12-29"},
    "expiry_reminder": {"name": "Asha", "plan_name": "Starter", "expires_at": "2026-12-29"},
    "tamper_alert": {"user_email": "asha@example.com", "reason": "invalid", "app_version": "1", "detected_at": "2026-12-29"},
}


@pytest.mark.parametrize("template", SAMPLES)
def test_all_seven_templates_have_text_and_html_and_firangi_branding(template):
    msg = render_message(sender="sender@example.com", recipient="user@example.com", template=template, values=SAMPLES[template])
    assert msg["From"].addresses[0].display_name == "Firangi"
    assert "Firangi" in str(msg["Subject"])
    assert msg.get_body(preferencelist=("plain",)).get_content().startswith("Firangi")
    html = msg.get_body(preferencelist=("html",)).get_content()
    assert "viewport" in html and "Firangi" in html
    if template.endswith("_otp"):
        assert "012345" in html
    if template == "activation_invoice":
        assert "FRG-S20-TEST-TEST" in html and "20" in html and "order-1" in html


def test_html_escaping_and_header_injection_rejection():
    values = {**SAMPLES["signup_otp"], "name": '<script>alert("x")</script>'}
    msg = render_message(sender="sender@example.com", recipient="user@example.com", template="signup_otp", values=values)
    html = msg.get_body(preferencelist=("html",)).get_content()
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert '<script>alert("x")</script>' in msg.get_body(preferencelist=("plain",)).get_content()
    with pytest.raises(ValueError):
        render_message(sender="sender@example.com", recipient="u@example.com\nBcc: attacker@example.com", template="signup_otp", values=values)
    with pytest.raises(ValueError):
        render_message(sender="sender@example.com", recipient="u@example.com", template="signup_otp", values={"name": "Asha", "otp": "123456"})
    with pytest.raises(ValueError):
        render_message(sender="sender@example.com", recipient="u@example.com", template="signup_otp", values={**values, "otp": "１２３４５６"})


def test_tls_configuration_and_smtp_acceptance():
    async def exercise():
        calls = []
        async def transport(message, **kwargs):
            calls.append((message, kwargs))
            return {}, "accepted"
        mailer = BrevoMailer(username="smtp-user", password="super-secret", sender="sender@example.com", send=transport)
        msg = render_message(sender=mailer.sender, recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"])
        assert await mailer.send_once(msg, "user@example.com", 2) == "accepted"
        options = calls[0][1]
        assert options["hostname"] == "smtp-relay.brevo.com" and options["port"] == 587
        assert options["start_tls"] is True and options["use_tls"] is False and options["validate_certs"] is True
        assert options["recipients"] == ["user@example.com"]
        assert "super-secret" not in repr(mailer)
    run(exercise())


def test_only_brevo_allowed_and_partial_config_rejected():
    with pytest.raises(ValueError):
        BrevoMailer(username="user", password="pass", sender="sender@example.com", hostname="other.example.com")
    with pytest.raises(ValueError):
        BrevoMailer(username="user", password="pass", sender="sender@example.com", port=465)
    assert queue_from_settings(Settings(_env_file=None, brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email="")) is None
    with pytest.raises(ValueError):
        queue_from_settings(Settings(_env_file=None, brevo_smtp_user="user", brevo_smtp_pass="", brevo_sender_email=""))


def test_transient_errors_retry_then_accept_without_revealing_error(caplog):
    async def exercise():
        calls = 0
        async def transport(message, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise SMTPConnectError("private credential or message")
            if calls == 2:
                raise SMTPResponseException(451, "private credential or message")
            return {}, "accepted"
        queue = EmailDeliveryQueue(BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport), retry_delay_seconds=0)
        queue.start()
        result = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        await queue.close()
        assert result.status == "accepted" and result.attempts == 3 and calls == 3
    run(exercise())
    assert "private credential" not in caplog.text and "012345" not in caplog.text


def test_transient_failures_stop_at_maximum_attempts():
    async def exercise():
        calls = 0
        async def transport(message, **kwargs):
            nonlocal calls
            calls += 1
            raise SMTPResponseException(451, "temporary")
        queue = EmailDeliveryQueue(BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport), max_attempts=2, retry_delay_seconds=0)
        queue.start()
        result = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        await queue.close()
        assert result.status == "failed" and result.attempts == 2 and calls == 2
    run(exercise())


def test_permanent_failure_no_retry_and_refused_result():
    async def exercise():
        async def denied(message, **kwargs):
            raise SMTPResponseException(550, "denied")
        mailer = BrevoMailer(username="user", password="secret", sender="sender@example.com", send=denied)
        queue = EmailDeliveryQueue(mailer, retry_delay_seconds=0)
        queue.start()
        result = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        assert result.status == "failed" and result.attempts == 1
        await queue.close()
        async def refused(message, **kwargs):
            return {"user@example.com": "refused"}, "partial"
        msg = render_message(sender="sender@example.com", recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"])
        mailer = BrevoMailer(username="user", password="secret", sender="sender@example.com", send=refused)
        assert await mailer.send_once(msg, "user@example.com", 1) == "failed"
    run(exercise())


def test_no_downgrade_when_starttls_unavailable():
    async def exercise():
        count = 0
        async def transport(message, **kwargs):
            nonlocal count
            count += 1
            raise SMTPNotSupported("STARTTLS unavailable")
        mailer = BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport)
        msg = render_message(sender=mailer.sender, recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"])
        assert await mailer.send_once(msg, "user@example.com", 1) == "failed"
        assert count == 1
    run(exercise())


def test_expired_message_not_sent_and_retry_does_not_outlive_deadline():
    async def exercise():
        calls = 0
        async def transport(message, **kwargs):
            nonlocal calls
            calls += 1
            raise SMTPResponseException(451, "temporary")
        queue = EmailDeliveryQueue(BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport), retry_delay_seconds=2)
        queue.start()
        expired = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline(-1))
        assert expired.status == "expired" and expired.attempts == 0 and calls == 0
        retry = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline(1))
        assert retry.status == "expired" and retry.attempts == 1 and calls == 1
        await queue.close()
    run(exercise())


def test_uncertain_timeout_is_not_retried():
    async def exercise():
        calls = 0
        async def transport(message, **kwargs):
            nonlocal calls
            calls += 1
            await asyncio.sleep(1)
            return {}, "accepted"
        mailer = BrevoMailer(username="user", password="secret", sender="sender@example.com", timeout_seconds=0.01, send=transport)
        queue = EmailDeliveryQueue(mailer, retry_delay_seconds=0)
        queue.start()
        result = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        await queue.close()
        assert result.status == "unknown" and result.attempts == 1 and calls == 1
    run(exercise())


def test_queue_is_bounded_and_shutdown_resolves_pending_jobs():
    async def exercise():
        started = asyncio.Event()
        async def transport(message, **kwargs):
            started.set()
            await asyncio.Event().wait()
        queue = EmailDeliveryQueue(BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport), max_queue=1)
        queue.start()
        first = queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        await started.wait()
        second = queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        with pytest.raises(asyncio.QueueFull):
            queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
        await queue.close()
        assert (await first).status == "unknown"
        assert (await second).status == "shutdown"
    run(exercise())


def test_unexpected_transport_error_is_unknown_and_not_retried(caplog):
    async def exercise():
        calls = []
        async def transport(message, **kwargs):
            calls.append("attempt")
            # Simulates a failure after SMTP DATA could already have been accepted.
            raise RuntimeError("private-message-and-credential")
        mailer = BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport)
        queue = EmailDeliveryQueue(mailer, retry_delay_seconds=0)
        queue.start()
        try:
            result = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
            assert result.status == "unknown" and result.attempts == 1
            assert calls == ["attempt"]
        finally:
            await queue.close()
    run(exercise())
    assert "private-message" not in caplog.text and "012345" not in caplog.text


def test_unexpected_queue_failure_does_not_assert_non_delivery():
    async def exercise():
        async def transport(message, **kwargs):
            return {}, "accepted"
        queue = EmailDeliveryQueue(BrevoMailer(username="user", password="secret", sender="sender@example.com", send=transport))
        async def failed_after_possible_send(job):
            raise RuntimeError("private-message")
        queue._deliver = failed_after_possible_send
        queue.start()
        try:
            result = await queue.submit(recipient="user@example.com", template="signup_otp", values=SAMPLES["signup_otp"], expires_at=deadline())
            assert result.status == "unknown" and result.attempts is None
        finally:
            await queue.close()
    run(exercise())
