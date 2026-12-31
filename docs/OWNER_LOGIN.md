# Experimental owner login (Phase 19)

**Not production-ready.** This phase authenticates the seeded MongoDB owner and issues an owner-scoped token. Phase 20 adds a separate owner session guard and protected owner router; see [SESSION_CLEANUP_GUARDS.md](SESSION_CLEANUP_GUARDS.md). No admin/quota bypass should be exposed based on token signature, a role claim, a client flag, or the owner plan. No real accounts, credentials or privileges should rely on this code yet.

## Bootstrap and optional email factor

The explicit seed creates `_id: primary` in `owner_config` with a normalized owner email and Argon2id password hash. Set `OWNER_EMAIL_2FA_ENABLED=true` **before first seed** to require an emailed second factor; omitted/false leaves password-only login. Legacy owner records with no flag also default to password-only. Seed is insert-only: rerunning it with a different value **does not change an existing owner**. Confirm actual persisted configuration securely; do not assume an environment change enabled 2FA. The owner login address is the recipient, not `OWNER_ALERT_EMAIL`. Never share bootstrap passwords or SMTP credentials in the repository, chat, process arguments or logs. See [SEED_SETUP.md](SEED_SETUP.md).

There is no self-service 2FA, owner password rotation/reset, recovery or secure management API. Existing-owner configuration changes require a carefully reviewed privileged database procedure. To invalidate in-flight attempts and challenges, such a change must atomically advance both `session_version` and `owner_otp_generation`, clear owner session fields including `session_last_activity_at` and update credentials/2FA state; coordinate all application instances. Older code, counter resets, backup restoration or an uncoordinated/ABA config change can defeat these checks. No production change procedure has been validated. Email OTP is not phishing-resistant, depends on mailbox security, and is not a substitute for stronger MFA.

## API

- `POST /auth/owner/login`: JSON `email`, `password`. Missing/wrong credentials produce generic 401. For password-only owner configuration, success returns HTTP 200 with `access_token`, `token_type: bearer`, and `expires_in: 900`. For 2FA-enabled owners, success returns 202 `{"verification_required": true}` without a token; this means neither delivery nor inbox receipt.
- `POST /auth/owner/login/confirm`: JSON `email`, `password`, `otp`. Password is checked again. Correct current OTP issues an owner-scoped 15-minute token; incorrect/expired/used/locked code returns 400 `INVALID_OWNER_OTP`. The endpoints do not accept roles, owner flags or session IDs from clients.
- Phase 20 protects `/owner/session` with a fresh owner guard. The user-only `/auth/session` and `/auth/logout` reject owner tokens. A signed token alone does not establish current owner state. The guarded `POST /owner/logout` attempts current-session revocation; see [session cleanup and guards](SESSION_CLEANUP_GUARDS.md) for uncertainty, in-flight calls and remaining live verification.

Both calls use an owner-specific IP/email login limiter (20/IP and 5/email per 15 minutes); sending/confirmation additionally use the existing shared OTP send/verify buckets. Cooldown, account lockout and shared limits can be exhausted maliciously, causing denial of service; requests with invalid JSON are validated before route limiting. Deploy edge limits and a trusted proxy, and review account enumeration and timing (dummy password work does not guarantee indistinguishable responses). Never log request bodies, passwords, OTPs, emails, bearer tokens or MongoDB/SMTP errors.

## State, races and failure

Password-only issuance uses a primary majority-read and a majority-write conditional update that checks the authenticated owner identity, password hash, owner flag, 2FA setting, session version and challenge generation. A successful login stores a new random owner session ID, version and expiry. Email 2FA additionally uses a MongoDB transaction with snapshot reads and majority writes to create a 10-minute HMAC code. A server-time 60-second cooldown and generation invalidate older challenges; no still-unexpired code is deliberately reused. It is bound to owner email, credential-hash-derived keyed binding and session version. Confirmation atomically consumes one of at most five attempts and updates the owner session, subject to those same state checks. Application clocks also participate in expiry, so clocks must be synchronized. Database TTL is cleanup only.

A concurrent change or unknown commit may return 503 or an invalid challenge; **503/disconnection does not prove the write failed**. Mail is an in-memory queue: a successful transaction may invalidate the previous OTP even if sending fails or is lost; wait for cooldown and request again, subject to rate limits. If an owner token is lost after a committed session update, reauthenticate; a new login replaces stored session state. The Phase 20 owner guard rejects the previous token on later checked requests; an already authorized request may remain in flight. Requests already in flight require their own checks. Replica-set failover, transaction retries, indexing, clock skew and concurrent multi-instance behavior remain unverified.

2FA requires configured Brevo and a transaction-capable MongoDB replica set/sharded cluster; standalone Compose returns 503. Password-only issuance uses a single majority-write update, but still needs MongoDB. Real SMTP delivery, throttling, monitoring, durable delivery, compromised-mailbox recovery and secure deployment have not been tested.

## Tests

`PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_owner_login.py` checks mocked behavior. Set `MONGO_REPLICA_TEST_URI` only for an **isolated test replica set** to run an optional test which creates and drops a random database. Mocks serialize transactions and cannot demonstrate real MongoDB conflicts, majority, failover, or Brevo delivery. Live verification and security review remain pending.


## Unverified Android privacy UX

The Android source requests clearing visible password and OTP strings when the app pauses or the shell is disposed. Owner and session-transfer confirmation now display a password field because the server rechecks the password and the user may need to re-enter it after a pause. An already-sent request may still complete, and JVM, keyboard, network and server copies cannot be securely erased this way. No new device/build verification or secure owner recovery mechanism is claimed.

## Additional lockout tests

Hosted disposable single-node replica run [52889325234](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52889325234) exercised owner OTP attempt exhaustion, rejection of the locked code, a replacement challenge and replay rejection; the queue was fake and the cooldown was artificially aged. A separate in-process HTTP test used the real owner service and MongoDB limiter to exhaust the configured password-login email bucket, then artificially aged its window and authenticated successfully. These tests do not cover real inbox delivery, compromised-mailbox or lost-credential recovery, multi-node failover, rate-limit evasion or production denial-of-service resistance.
