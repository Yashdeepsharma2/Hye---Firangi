"""Brevo-only transactional SMTP and a bounded, in-memory retry queue.

The queue is deliberately volatile: message bodies (including codes) are never
persisted or logged here. SMTP acceptance is not proof of inbox delivery.
"""

import asyncio
import html
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.headerregistry import Address
from email.message import EmailMessage
from typing import Any, Callable, Literal, Mapping

import aiosmtplib
from aiosmtplib.errors import SMTPConnectError, SMTPNotSupported, SMTPRecipientsRefused, SMTPResponseException
from email_validator import EmailNotValidError, validate_email

from app.config import Settings
from app.services.mail_budget import MailSendBudget

BREVO_HOST = "smtp-relay.brevo.com"
BREVO_PORT = 587

# Constant subjects and field names prevent untrusted input entering headers.
_TEMPLATES: dict[str, tuple[str, tuple[str, ...]]] = {
    "signup_welcome": ("Welcome to Firangi", (
        "Hello {name},", "Your email has been verified. Welcome to Firangi!",
        "If you did not sign up, please contact support.")),
    "signup_otp": ("Firangi signup verification", (
        "Hello {name},", "Your signup verification code is {otp}.",
        "This code expires in {expires_minutes} minutes. Do not share it.")),
    "password_reset_otp": ("Firangi password reset", (
        "Hello {name},", "Your password reset code is {otp}.",
        "This code expires in {expires_minutes} minutes. If you did not request it, ignore this email.")),
    "owner_2fa_otp": ("Firangi owner login verification", (
        "Hello {name},", "Your owner login code is {otp}.",
        "This code expires in {expires_minutes} minutes. Do not share it.")),
    "session_transfer_otp": ("Firangi session transfer", (
        "Hello {name},", "Your new-phone session transfer code is {otp}.",
        "This code expires within {expires_minutes} minutes or when the current session ends. Do not share it.")),
    "session_transfer_alert": ("Firangi session transferred", (
        "Hello {name},", "Your Firangi session moved to {phone_label}.",
        "If this was not you, secure your account and contact support.")),
    "activation_invoice": ("Firangi plan activation and invoice", (
        "Hello {name},", "Plan: {plan_name}", "Amount paid: ₹{amount}",
        "Order / invoice reference: {order_id}", "Purchase date: {purchased_at}",
        "Your activation code: {activation_code}", "Redeem this code using your verified Firangi email.")),
    "owner_order_alert": ("Firangi new order", (
        "Buyer: {buyer_name}", "Email: {buyer_email}", "Mobile: {mobile}",
        "Plan: {plan_name}", "Amount: ₹{amount}", "UTR: {utr}",
        "Order reference: {order_id}", "Submitted at: {purchased_at}")),
    "expiry_reminder": ("Firangi plan expiry reminder", (
        "Hello {name},", "Your {plan_name} plan expires on {expires_at}.",
        "Open Firangi to review your plan.")),
    "integrity_warning": ("Firangi integrity alert", (
        "Repeated client integrity reports were rejected.", "Reason: {reason}",
        "App version code: {app_version}", "Time: {detected_at}")),
    "tamper_alert": ("Firangi security alert", (
        "A Firangi integrity event was reported.", "Account: {user_email}",
        "Reason: {reason}", "App version: {app_version}", "Time: {detected_at}")),
}


def _address(value: str) -> str:
    if not isinstance(value, str) or "\n" in value or "\r" in value:
        raise ValueError("Invalid email address")
    try:
        # No DNS lookup or SMTPUTF8 requirement; verified ownership is a separate flow.
        return validate_email(value, check_deliverability=False, allow_smtputf8=False).normalized
    except EmailNotValidError:
        raise ValueError("Invalid email address") from None


def render_message(*, sender: str, recipient: str, template: str,
                   values: Mapping[str, Any]) -> EmailMessage:
    """Create one text+HTML email from a controlled template, escaping inputs."""
    if template not in _TEMPLATES or not isinstance(values, Mapping):
        raise ValueError("Invalid email template")
    subject, lines = _TEMPLATES[template]
    safe_values: dict[str, str] = {}
    for key, value in values.items():
        if not isinstance(key, str) or not isinstance(value, (str, int)) or isinstance(value, bool):
            raise ValueError("Invalid template value")
        text = str(value)
        if not text.strip() or len(text) > 500 or "\r" in text or "\n" in text:
            raise ValueError("Invalid template value")
        safe_values[key] = text
    if template.endswith("_otp") and (not safe_values.get("otp", "").isascii()
                                      or not safe_values.get("otp", "").isdigit()
                                      or len(safe_values.get("otp", "")) != 6):
        raise ValueError("OTP must be six digits")
    try:
        plain_lines = [line.format_map(safe_values) for line in lines]
        escaped_values = {key: html.escape(value, quote=True) for key, value in safe_values.items()}
        html_lines = [line.format_map(escaped_values) for line in lines]
    except KeyError:
        raise ValueError("Missing template value") from None
    message = EmailMessage()
    message["From"] = Address(display_name="Firangi", addr_spec=_address(sender))
    message["To"] = _address(recipient)
    message["Subject"] = subject
    message.set_content("Firangi\n\n" + "\n".join(plain_lines) + "\n")
    paragraphs = "".join(f'<p style="line-height:1.5;margin:0 0 12px">{line}</p>' for line in html_lines)
    markup = ("<!doctype html><html><head><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
              "</head><body style=\"margin:0;background:#f5f6fa;font-family:Arial,sans-serif\">"
              "<div style=\"max-width:560px;margin:24px auto;padding:24px;background:#fff;border-radius:12px\">"
              '<h1 style="font-size:24px;color:#253765">Firangi</h1>' + paragraphs +
              "</div></body></html>")
    message.add_alternative(markup, subtype="html")
    return message


@dataclass(frozen=True)
class DeliveryResult:
    # "accepted" means SMTP server accepted the message, not inbox delivery.
    status: Literal["accepted", "expired", "failed", "unknown", "shutdown"]
    attempts: int | None


class BrevoMailer:
    """Single-recipient sender with forced STARTTLS and certificate validation."""

    def __init__(self, *, username: str, password: str, sender: str,
                 hostname: str = BREVO_HOST, port: int = BREVO_PORT,
                 timeout_seconds: float = 15, send: Callable[..., Any] | None = None,
                 budget: Any = None):
        if hostname.strip().lower() != BREVO_HOST or port != BREVO_PORT:
            raise ValueError("Brevo SMTP must use smtp-relay.brevo.com port 587")
        if not username.strip() or not password.strip() or timeout_seconds <= 0:
            raise ValueError("Brevo SMTP credentials and a positive timeout are required")
        self._username = username
        self._password = password
        self.sender = _address(sender)
        self._timeout = timeout_seconds
        self._send = send or aiosmtplib.send
        self._budget = budget

    @classmethod
    def from_settings(cls, settings: Settings, *, budget: MailSendBudget) -> "BrevoMailer":
        return cls(username=settings.brevo_smtp_user.get_secret_value(),
                   password=settings.brevo_smtp_pass.get_secret_value(),
                   sender=settings.brevo_sender_email,
                   hostname=settings.brevo_smtp_host, port=settings.brevo_smtp_port, budget=budget)

    async def send_once(self, message: EmailMessage, recipient: str, timeout: float) -> Literal["accepted", "retry", "failed", "unknown"]:
        # Consume budget before each network attempt, including SMTP retries.
        # A timeout/unknown Mongo write may have consumed capacity; do not send.
        if self._budget is None or timeout <= 0:
            return "failed"
        deadline = asyncio.get_running_loop().time() + timeout
        try:
            allowed = await asyncio.wait_for(self._budget.acquire(), timeout=timeout)
            if allowed is not True:
                return "failed"
        except Exception:
            return "failed"
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            return "failed"
        try:
            refused, _ = await asyncio.wait_for(self._send(
                message, sender=self.sender, recipients=[recipient],
                hostname=BREVO_HOST, port=BREVO_PORT, username=self._username, password=self._password,
                start_tls=True, use_tls=False, validate_certs=True, timeout=remaining,
            ), timeout=remaining)
            return "failed" if refused else "accepted"
        except SMTPResponseException as exc:
            return "retry" if 400 <= exc.code < 500 else "failed"
        except SMTPConnectError:
            # A connection failure happens before the message was submitted.
            return "retry"
        except (TimeoutError, OSError):
            # The server may have accepted DATA before disconnecting; no blind retry.
            return "unknown"
        except (SMTPNotSupported, SMTPRecipientsRefused):
            # STARTTLS unavailable or no recipient accepted; do not downgrade.
            return "failed"
        except Exception:
            # Unexpected failures can occur after DATA was accepted. Never log
            # details or assert non-delivery when the outcome is unknowable.
            return "unknown"


@dataclass(repr=False)
class _Job:
    recipient: str
    message: EmailMessage
    expires_at: datetime
    result: asyncio.Future[DeliveryResult] = field(repr=False)


class EmailDeliveryQueue:
    """Bounded process-local queue. Queued messages are lost on process exit."""

    def __init__(self, mailer: BrevoMailer, *, max_queue: int = 100,
                 max_attempts: int = 3, retry_delay_seconds: float = 1):
        if max_queue < 1 or max_attempts < 1 or retry_delay_seconds < 0:
            raise ValueError("Invalid email queue configuration")
        self._mailer = mailer
        self._queue: asyncio.Queue[_Job] = asyncio.Queue(maxsize=max_queue)
        self._max_attempts = max_attempts
        self._retry_delay = retry_delay_seconds
        self._worker: asyncio.Task[None] | None = None
        self._closing = False

    def start(self) -> None:
        if self._worker is not None or self._closing:
            raise RuntimeError("Email queue cannot be started")
        self._worker = asyncio.create_task(self._run())

    def submit(self, *, recipient: str, template: str, values: Mapping[str, Any],
               expires_at: datetime) -> asyncio.Future[DeliveryResult]:
        if self._worker is None or self._worker.done() or self._closing:
            raise RuntimeError("Email queue is not running")
        if not isinstance(expires_at, datetime) or expires_at.utcoffset() is None:
            raise ValueError("An aware expiry time is required")
        recipient = _address(recipient)
        message = render_message(sender=self._mailer.sender, recipient=recipient, template=template, values=values)
        future = asyncio.get_running_loop().create_future()
        # QueueFull is raised to caller; message is not accepted when saturated.
        self._queue.put_nowait(_Job(recipient, message, expires_at.astimezone(timezone.utc), future))
        return future

    async def _deliver(self, job: _Job) -> DeliveryResult:
        attempts = 0
        while attempts < self._max_attempts:
            remaining = (job.expires_at - datetime.now(timezone.utc)).total_seconds()
            if remaining <= 0:
                return DeliveryResult("expired", attempts)
            attempts += 1
            status = await self._mailer.send_once(job.message, job.recipient, min(self._mailer._timeout, remaining))
            if status != "retry":
                return DeliveryResult(status, attempts)
            if attempts >= self._max_attempts:
                return DeliveryResult("failed", attempts)
            delay = self._retry_delay * (2 ** (attempts - 1))
            remaining = (job.expires_at - datetime.now(timezone.utc)).total_seconds()
            if remaining <= delay:
                return DeliveryResult("expired", attempts)
            await asyncio.sleep(delay)
        return DeliveryResult("failed", attempts)

    async def _run(self) -> None:
        while True:
            job = await self._queue.get()
            try:
                result = await self._deliver(job)
                if not job.result.done():
                    job.result.set_result(result)
            except asyncio.CancelledError:
                # An in-flight SMTP attempt could have been accepted before shutdown.
                if not job.result.done():
                    job.result.set_result(DeliveryResult("unknown", None))
                raise
            except Exception:
                # An internal failure may have happened after an SMTP attempt.
                if not job.result.done():
                    job.result.set_result(DeliveryResult("unknown", None))
            finally:
                self._queue.task_done()
                # Do not retain a completed message while awaiting the next job.
                del job

    async def close(self) -> None:
        self._closing = True
        if self._worker is not None:
            self._worker.cancel()
            try:
                await self._worker
            except asyncio.CancelledError:
                pass
            self._worker = None
        while not self._queue.empty():
            job = self._queue.get_nowait()
            if not job.result.done():
                job.result.set_result(DeliveryResult("shutdown", 0))
            self._queue.task_done()


def queue_from_settings(settings: Settings, *, db: Any = None) -> EmailDeliveryQueue | None:
    """Enable the queue only when all credentials are configured; reject partial config."""
    configured = (settings.brevo_smtp_user.get_secret_value(),
                  settings.brevo_smtp_pass.get_secret_value(), settings.brevo_sender_email)
    if not any(value.strip() for value in configured):
        return None
    if not all(value.strip() for value in configured):
        raise ValueError("Configure all Brevo SMTP credentials and sender, or leave all blank")
    if db is None or settings.brevo_send_limit_per_hour is None or settings.brevo_send_limit_per_day is None:
        raise ValueError("Configured SMTP requires a shared database and explicit hourly/daily send budgets")
    budget = MailSendBudget(db, per_hour=settings.brevo_send_limit_per_hour, per_day=settings.brevo_send_limit_per_day)
    return EmailDeliveryQueue(BrevoMailer.from_settings(settings, budget=budget))
