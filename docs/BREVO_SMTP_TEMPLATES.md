# Firangi — Brevo SMTP templates and queue

Phase 05 provides a transactional mail service. Signup initiation and signup resend queue OTP mail, and verification queues best-effort welcome mail; session transfer queues an OTP and a best-effort alert. Password reset and optional owner email 2FA also queue OTPs; repeated rejected integrity reports may queue a best-effort throttled alert; billing and owner approval remain future work. Real Brevo delivery has not yet been tested.

## Brevo setup

1. Activate transactional sending in Brevo; authenticate the sending domain and create a verified sender. Brevo is an outgoing SMTP relay, not an inbox provider: use a separate mailbox for receiving replies and verification messages.
2. In Brevo SMTP settings copy the displayed SMTP login and create a dedicated SMTP key. The SMTP key is not the API key or Brevo account password.
3. Configure `BREVO_SMTP_HOST=smtp-relay.brevo.com`, `BREVO_SMTP_PORT=587`, `BREVO_SMTP_USER`, `BREVO_SMTP_PASS`, and `BREVO_SENDER_EMAIL` in a secret manager or an ignored local `.env`. Never commit or paste credentials into chat. This implementation deliberately accepts only the Brevo host on port 587, and requires STARTTLS with certificate validation; it will not fall back to plaintext.
4. Check your current Brevo account limits, domain authentication, delivery logs and host outbound SMTP access before launch. SMTP acceptance is **not** proof of inbox delivery. A verified sender/domain may incur costs outside the free tier.

When all three credential/sender values are empty, the application leaves the queue disabled. Partial SMTP configuration is rejected at startup. When configured, the queue starts with the FastAPI lifespan, after MongoDB connects, and closes on shutdown. Signup and transfer routes enqueue mail, but do not guarantee delivery.

## Templates and required values

All templates produce plain-text and mobile-friendly HTML alternatives with the visible sender name **Firangi**. HTML values are escaped; subjects are fixed.

| Template key | Required values |
|---|---|
| `signup_welcome` | `name` |
| `signup_otp` | `name`, `otp`, `expires_minutes` |
| `password_reset_otp` | `name`, `otp`, `expires_minutes` |
| `owner_2fa_otp` | `name`, `otp`, `expires_minutes` |
| `session_transfer_otp` | `name`, `otp`, `expires_minutes` |
| `session_transfer_alert` | `name`, `phone_label` |
| `activation_invoice` | `name`, `plan_name`, `amount`, `order_id`, `purchased_at`, `activation_code` |
| `owner_order_alert` | `buyer_name`, `buyer_email`, `mobile`, `plan_name`, `amount`, `utr`, `order_id`, `purchased_at` |
| `expiry_reminder` | `name`, `plan_name`, `expires_at` |
| `integrity_warning` | `reason`, `app_version`, `detected_at` |
| `tamper_alert` | `user_email`, `reason`, `app_version`, `detected_at` |

The activation email is a payment summary, not a claim that a tax-compliant invoice has been generated. Buyer/order validation, payment approval, legal invoice requirements, code generation and redemption belong to later phases.

## Queue behavior and integration

Auth and future billing services may call `app.state.mail_queue.submit(recipient=..., template=..., values=..., expires_at=...)` and await the returned future. `expires_at` must be timezone-aware and must be the **actual** validity deadline for the OTP/code; the caller is responsible for storing and enforcing the same deadline. The queue checks it before each attempt and bounds the SMTP operation by the remaining time. An email accepted just before expiry can still arrive late; receivers must reject expired values.

- The bounded queue and up to three attempts are **in memory only**. Bodies (including OTPs and codes) are not deliberately persisted or logged by this service. A process crash or restart loses queued messages; mail cannot be recovered from this queue. User-facing flows must handle failure and allow safe reissue.
- Explicit transient SMTP rejection and connection-establishment errors get bounded exponential-backoff retries. A timeout, disconnect or unexpected transport/queue error may occur after the server accepted the email; the result is `unknown`, not an automatic retry that may duplicate a message. Explicit unsupported STARTTLS or refusal of all recipients still fails without downgrade.
- Results are `accepted` (SMTP accepted, not delivery), `expired`, `failed`, `unknown`, or `shutdown`. Shutdown marks an in-flight submission `unknown` because its outcome may be uncertain. A full queue raises `asyncio.QueueFull` and does not accept the job.
- The queue is per process, has no durable outbox, cross-instance coordination, priority, monitoring, rate limits, or delivery/bounce tracking. Those controls and other OTP-purpose resends remain future work; signup verification has its own five-attempt limit and signup resend has a 60-second cooldown. Cancelling the returned future is not a cancellation guarantee for an already enqueued send.
- Do not log queue arguments, email bodies, SMTP exception text, OTPs, activation codes, or credentials. Provider-side delivery logs and external email retention have their own privacy implications.

Tests mock SMTP and do not contact Brevo. Before launch, test a verified sender to a controlled inbox, review Brevo logs, inspect authentication results, and test failure/expiry handling without exposing credentials. Real connectivity/delivery remains pending in this environment.
