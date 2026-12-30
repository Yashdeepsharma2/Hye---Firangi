# Firangi Phase 08 — MongoDB storage models

`backend-api/app/models/` contains Pydantic storage records for users, owners, plans, orders, OTPs, activation codes, usage logs, tamper events, and app releases. They validate data when explicitly invoked; **they do not themselves create routes, enforce database-wide schemas, implement verification or sessions, or enforce quotas**. No hardware tracking identifier fields are defined. Unknown fields are rejected by these models.

## Use and serialization

- Read a MongoDB record with the relevant `Model.model_validate(document)`; the shared `MongoDatabase` client decodes BSON dates as timezone-aware UTC datetimes. Naive datetimes are rejected. `_id` may be a MongoDB ObjectId or a string; owner configuration specifically uses `_id: primary`.
- Call `record.to_mongo()` to revalidate the complete record and obtain Python/BSON-compatible storage values, including the protected password/OTP/code hash fields. This dictionary contains sensitive values: **never log or return it to a client**.
- Password hashes, active session IDs, and OTP/code digests are omitted from ordinary `model_dump()` and model `repr`; personal data such as order UTRs may still appear in ordinary dumps. Storage models are not safe generic API response schemas. Build purpose-specific request/response DTOs and apply authorization before exposing any field. Validation errors can contain input values in structured error details; do not log or return raw validation details containing secrets or personal data.
- Do not accept storage models directly as untrusted client requests. Fields such as role/owner flags, verification, session version, quota, status, dates, and plan are server-owned. Validate authorization and allowed transitions separately.
- Direct Motor writes can bypass Pydantic. Future repositories must validate every read/write and restrict database permissions. Database schema validators/migrations and real MongoDB roundtrip tests are still pending.

## Important semantics

- Emails are validated and normalized by `app.core.email.canonical_email` at model validation; `app.db.mongo.normalize_email` uses the same function. Database unique indexes do not themselves normalize values; all write and lookup paths must use the same canonicalization.
- `User` only stores an Argon2id-formatted password hash, not a plaintext password; password verification is performed separately by the security helper. `Owner` requires the singleton ID and explicitly supplied owner/quota flags. A valid user/owner model does not authenticate a session or authorize an owner bypass.
- OTP and activation records contain only digests, never raw codes. Future flows must use keyed digests, rate limits, atomic single-use operations, and expiry checks. MongoDB TTL deletion is asynchronous.
- Limited plans require finite nonnegative quotas and a positive step cap. Unlimited plans must be free, owner-only, non-public, with null limits. These checks do not grant access; future server-side owner authorization and quota enforcement remain mandatory. The seeded plans remain inactive.
- Orders keep a price snapshot, UTR, buyer and status data; no plaintext activation code is included. Validating a record does not verify UPI payment, enforce unique UTR, or enforce the order state machine.
- `TaskLog.output_tokens` includes `thinking_tokens`; the gateway must normalize provider usage reports accordingly. `estimated_cost_inr` is an approximate finite number, not an exact accounting ledger. Raw prompts and content are not part of the model.
- Tamper events may contain sensitive email/IP information; retention and access rules remain future work. A published release requires version, HTTPS GitHub Releases APK URL, and both SHA-256 hashes; this is only metadata validation, not proof of signature or an authorized repository. Future OTA code must validate the official repository, APK and signing certificate.

The unit suite checks validation, nested quota constraints, sensitive-field serialization, seeded records and BSON compatibility. Live database seed/model roundtrip tests are opt-in and currently unverified in this environment; see [SEED_SETUP.md](SEED_SETUP.md).

- Signup stores a user-bound OTP record and optional 24-hour `unverified_expires_at` with a partial user TTL index. Signup verification atomically unsets this field when marking verified and enforces expiry in its transaction; live verification is pending. See [SIGNUP.md](SIGNUP.md).

- Signup user records now carry `signup_otp_generation` and `signup_otp_sent_at`; signup OTPs carry `signup_generation`. Verification accepts only the current generation; older records without these fields are treated as generation zero. Resend/verification need a coordinated generation-aware deployment and a MongoDB replica set. See [SIGNUP_RESEND.md](SIGNUP_RESEND.md).

- Session metadata includes an optional fixed-choice friendly label and UTC start time; it is not a device identifier. Login and signup verification populate new sessions. Older sessions may have no metadata. See [LOGIN.md](LOGIN.md).

- Transfer challenges contain user/purpose/generation and bound session version/ID; `bound_session_id` and OTP hash are excluded from ordinary dumps/repr but included in `to_mongo()`. These records are sensitive. See [SESSION_TRANSFER.md](SESSION_TRANSFER.md).
