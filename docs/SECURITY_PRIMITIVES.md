# Firangi Phase 04 security primitives

`backend-api/app/core/security.py` provides building blocks only. Signup, login and transfer use some primitives. An experimental active-session dependency now guards `/auth/session` and `/auth/logout`, and selected integrity and math routes, but full authorization is **not implemented**. Do not treat these helpers as a complete production security system.

## Passwords

`hash_password` uses Argon2id with a random salt. `verify_password` checks a stored hash and returns `False` for mismatches or invalid hashes; `password_needs_rehash` indicates when a successful login should update an older hash. Signup and login have initial rate limits and separate bounded worker pools; broader brute-force protections and rehash-on-login remain future work. Argon2 is intentionally expensive; future async routes must also bound work.

## OTPs and codes

`generate_otp` generates a six-digit value using the system random source. `hash_verification_value` stores an HMAC-SHA256 digest rather than the short value itself; `verify_verification_value` uses constant-time digest comparison. Always use the same normalized subject and exact purpose for issuance and verification. Keep the server-side secret outside the database and app; never log codes, hashes, or secrets. Use a strong random secret and a planned rotation process: rotating it invalidates outstanding digests unless versioned keys are deliberately retained.

A keyed digest alone does not protect against online guessing: implement attempt limits, per-email/IP throttling, expiry, and atomic single use in the future OTP/code flows. TTL cleanup is asynchronous and must not replace application expiry checks.

## Session tokens

`new_session_id` creates a UUID v4. Access tokens use HS256 with a required server-side secret, issuer, audience, access-token type, expiry, normalized email, role, session ID and session version. Validation restricts the algorithm and required claims. The default lifetime is one hour, with a 24-hour maximum. Secrets must be at least 32 non-whitespace bytes; generate strong random secrets rather than human passwords.

A valid signature does **not** mean a session is active or a user is authorized. Future protected user routes must explicitly apply the active-session dependency, which checks the token and current database user, ban status, role, session ID, version and expiry. A revoked session remains cryptographically valid until expiry unless the database check is enforced. Secret rotation invalidates existing tokens unless a deliberate key-versioning strategy is added. `SECRET_ROTATION_REVIEW.md` documents synthetic cutover/recovery risks; it is not an approved production procedure. Never embed the server secret in Android.

## Nonces

`issue_nonce` creates a 256-bit random value and stores only its SHA-256 digest with UTC creation/expiry dates. Default validity is 60 seconds (maximum 300). `consume_nonce` uses one MongoDB `find_one_and_delete` with an expiry predicate, so only one concurrent request can consume an unexpired nonce. A TTL index cleans expired documents eventually; the expiry predicate is the actual access check.

Mocked tests cover behavior, but the live MongoDB race/TTL-index integration test remains pending until run against an isolated test deployment. Nonces alone do not authenticate an Android app, prevent tampering, or provide device attestation. A client-controlled shared secret or client-reported hashes must not be presented as trustworthy proof of an official build.

### Nonce majority writes and failover test

The currently unused `security_nonces` helper explicitly requests majority write concern for both issuance and atomic consumption. A write-concern error or lost response is not proof of non-consumption; callers must treat failures as unknown and never authorize from an error. Expiry is checked against application UTC time, so synchronized clocks remain necessary. TTL deletion is asynchronous. No application route currently uses this helper; the separately implemented integrity challenge has its own controls.

An opt-in manual CI job creates three unauthenticated loopback-only disposable MongoDB nodes, then runs `backend-api/tools/ci_replica_failover.py` against hard-coded local addresses. It tests a planned primary stepdown and concurrent consumers, including a nonce majority-consumed before election and another left unused. This is one controlled election/race, not a network partition, crash rollback, clock-skew, primary outage during every operation, multi-region or production durability proof. The test deliberately allows uncertain results and does not claim a timeout means a write failed. Never point it at real data. Hosted manual run 52899658549 passed this job on a disposable three-node replica; this is not production failover verification.
