# Experimental backend integrity metadata check (Phases 28–29)

**Not attestation, not a global access gate, and not production-ready.** The backend compares untrusted client-supplied data against published release metadata; an attacker can copy valid public values and fabricate every signal. A match returns `{"status":"metadata_match_unverified","attested":false}` and must **never** grant privileges, bypass a session guard, certify an APK or be interpreted as a genuine-device verdict. Other API routes do not require this check. The Android client does not yet call these endpoints; no Play Integrity or equivalent provider is implemented. Server-side authorization remains mandatory.

## Endpoints and release configuration

Both endpoints require the current **user** bearer/session guard and separate per-IP/per-email limits. `POST /integrity/challenge` returns a random 90-second nonce with `Cache-Control: no-store`. Only its SHA-256 digest is stored, bound to the user ID, session ID and version. `POST /integrity/check` accepts `nonce`, `package_name`, positive `version_code`, `apk_sha256`, `cert_sha256`, `dex_sha256`, and booleans `debuggable`, `debugger_detected`, `instrumentation_detected`, `native_available`. These are all claims, not independent evidence. The nonce is deleted atomically with majority write concern and a MongoDB server-time expiry predicate before evaluation; mismatched session/expired/reused nonces are rejected. A retry after timeout/503 may fail because the first request may already have consumed the nonce. Request a fresh challenge instead of reusing one. Synchronize app/server clocks; TTL cleanup is not enforcement.

A report must match configured `EXPECTED_PKG_NAME` and `EXPECTED_CERT_SHA256`, a published `app_releases` record for that version with matching `expected_cert_sha256`, `expected_apk_sha256` and new `expected_dex_sha256`, and the newest release's minimum supported version. Missing/corrupt release metadata or server configuration fails closed with 503. Mismatching claims or reported risky signals return 403 `INVALID_APP_INTEGRITY`; this denies the **check request only**. A published release without an expected DEX digest is unavailable for this check. Securely establish trusted release metadata using the final signed artifact and independently checked signer; the repository has no release-publishing/verification pipeline. The DEX format and tool are documented in [INTEGRITY_SIGNALS.md](INTEGRITY_SIGNALS.md).

## Rejection records and alerts

A rejected report records a fixed coarse reason (`invalid_nonce`, `metadata_mismatch`, or `untrusted_signals`), app version code, time and keyed pseudonymous subject digest. It deliberately stores no raw email, IP, nonce, hashes, session ID or client-supplied reason in the event. Events have a 30-day TTL timestamp, but MongoDB TTL deletion is asynchronous; legal/privacy retention, access controls, backup retention and operational review remain necessary. A failure to persist a rejection yields 503 and cannot turn it into an accepted check.

At three rejections for one pseudonymous subject within 15 minutes, the service tries a best-effort Brevo alert using the configured owner alert email; a limiter caps it to one per subject/hour and five globally/hour. Counting, limiting, queue and SMTP are not transactional with the event and delivery is not guaranteed. Reports are authenticated but can be malicious or spoofed; alerts can be induced and are **not evidence of tampering**. Do not automatically ban or revoke users based on these signals. Limiter/account exhaustion, multiple instances, failures, mail delivery and abuse behavior need live verification. The bounded queue is volatile and may lose alerts.

Mock tests cover matching/unverified response, mismatch, replay/concurrency, session binding, sanitized storage, throttled alerts and fail-closed dependencies. `MONGO_REPLICA_TEST_URI` enables isolated live tests that create and drop random databases. Hosted run 52812995194 passed single-node replica single-use and concurrent challenge checks. Multi-node failover, deployment rate limits, Brevo delivery and an independent security/privacy review remain pending. Requests already in flight when their session is revoked need separate atomic authorization checks; this endpoint produces no reusable integrity grant.

## Concurrent release-read cleanup

After consuming a nonce, release metadata reads run in an asyncio task group. A failed read or caller cancellation cancels and awaits its sibling; failures return a sanitized unavailable result. A nonce already consumed is not restored on failure or cancellation; obtain a fresh challenge instead of replaying. Driver cancellation does not guarantee an already-issued server read stopped. Fake tests cover sibling failure and cancellation; real replica behavior remains unverified. This metadata comparison is not attestation.

## Disposable MongoDB throttling test

Hosted single-node replica run 52904879983 exercised the real shared MongoDB subject and global hourly alert buckets: a concurrent burst for one synthetic subject, six subjects in total, and artificial ageing of stored timestamps. A fake queue was used; this does not test Brevo, mail delivery, malicious multi-account campaigns, production load or the deployment's edge controls. Window ageing was simulated rather than waiting an hour. Alerts remain best effort and do not attest tampering.

## Internal privacy and retention review

The source-level inventory and unresolved deployment, legacy-record, backup, mail and legal questions are in [INTEGRITY_EVENT_PRIVACY_REVIEW.md](INTEGRITY_EVENT_PRIVACY_REVIEW.md). This is not an independent review or approval.

The internal abuse-control source review and its unresolved production/independent-review gates are in [INTEGRITY_ABUSE_REVIEW.md](INTEGRITY_ABUSE_REVIEW.md).

## Candidate independent attestation design

A server-verified, action-bound future architecture and acceptance matrix are
described in [INDEPENDENT_ATTESTATION_DESIGN.md](INDEPENDENT_ATTESTATION_DESIGN.md).
It is a design only: no provider is selected or integrated and no current
metadata response becomes authorization or independent attestation.
