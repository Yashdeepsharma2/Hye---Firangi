# Experimental idle expiry and owner authorization (Phase 20)

**Not production-ready.** User sessions expire after **30 minutes of inactivity** and owner sessions after **10 minutes of inactivity**. These are fixed initial defaults, not user-configurable settings. The original absolute limits still apply: a user token lasts at most one hour and an owner token 15 minutes. Activity cannot extend either absolute expiry. MongoDB, application and provider clocks must be synchronized.

## Session activity and legacy rollout

Signup verification, user login, transfer, and owner login initialize `session_last_activity_at` using MongoDB server time. A successful request through the current user or owner guard performs a fresh primary linearizable read followed by an atomic **majority-write** touch. The write rechecks the identity, account/owner status, current session ID/version, absolute session and token expiry and idle deadline. A changed, revoked or idle-expired session cannot be revived by the touch. Both operations are bounded and fail closed; an uncertain write produces 503, not a stale authorization fallback. A touch can commit even when its response is lost. A valid request updates the idle clock even if its handler later fails. Requests not using these guards do not extend it.

The guards reject legacy active sessions with a missing/null activity timestamp; they do not guess or silently refresh it. Users must log in again (or use reset if necessary); the password login CAS can replace an idle/legacy session. Owners must authenticate again. An idle session cannot be transferred; log in normally after expiry. Pending transfer OTPs bound to the old session cannot replace an idle session. Coordinated deployment is essential: older app versions may create sessions without timestamps or ignore idle expiry. Do not run old and new authorization/issuance code concurrently, and plan for forced reauthentication and rollback effects.

## Owner-only router

`GET /owner/session` returns only `{"active": true}` with `Cache-Control: no-store`. Every route added to `app.routes.owner_admin.router` inherits `require_active_owner`; other routers are **not** automatically protected. The dependency requires exactly one bearer token with role `owner`, then checks the singleton `_id: primary` owner record, email, `is_owner`, current session ID/version and expiry with a primary linearizable `_id_`-hinted read and the atomic idle touch. User tokens are rejected; owner tokens are rejected by the user guard. Signed role claims or a client-provided owner flag alone never authorize a request. Missing/invalid credentials return 401 `INVALID_ACCESS_TOKEN`, revoked/stale sessions return 401 `SESSION_REVOKED`, and unavailable checks return 503 `SESSION_CHECK_UNAVAILABLE`.

No other owner business routes or quota bypasses are implemented. Every future owner endpoint must remain on the protected router or explicitly use the dependency, apply any further permissions, and use still-current session/account predicates atomically for sensitive writes. A guard is not a lock: requests authorized before a transfer, ban, logout, expiry or owner change may continue in flight; streams need periodic rechecks. Owner password/2FA administrative changes must atomically advance session and OTP generations, as described in [OWNER_LOGIN.md](OWNER_LOGIN.md). `POST /owner/logout` requires the same guard and atomically clears only the still-current owner session and increments its version, with a majority write and server-time token/session/idle checks. A confirmed result is 204 no-store. The installed Motor `update_one` does not support `maxTimeMS`; the code uses a client-side deadline, which does not guarantee termination of a server-side write. A timeout, cancellation or lost response can occur after commit; 503 or cancellation is not proof that revocation failed, and clients must not blindly retry an uncertain mutation. A subsequent sign-in may be necessary; local token deletion alone is not server revocation. In-flight previously authorized requests can still finish. Pending owner 2FA bound to the old version is invalidated. Fake tests cover these paths, but real replica-set/race/failover and Android device behavior remain unverified.

## Cleanup worker

Each app process runs a best-effort worker every 60 seconds after startup. Per pass, it clears up to 25 expired/idle user sessions and one owner session. Selection and clearing are a single conditional server-time update with majority write concern, bounded operation time, strict scalar version/session types and a version increment; it never deletes account documents. Live replacement/touch wins if the cleanup predicate is no longer true. Missing legacy activity counts as idle. A malformed record or maxed version can be skipped and needs operator review. The worker stops on shutdown; failure is sanitized in app logs and retried only on a later interval. Multiple workers can run, but production contention, monitoring, server load and collection scans require measurement.

Cleanup is not the authorization mechanism: guards enforce expiry synchronously even if the worker is stopped, delayed, overloaded or fails. Lazy login can replace an expired user session without waiting for cleanup. The per-request linearizable read and majority write increase latency and database/write costs and can become a hot spot; provider limits, index plans, replica/sharding compatibility, trusted proxies, edge rate limits and monitoring require deployment testing. TTL indexes must never delete account records for session expiry. Requests validated before revocation cannot automatically be cancelled.

## Verification

`PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_session_cleanup_guards.py` exercises fake database role isolation, idle checks, touch/cleanup races, failure and lifecycle. `MONGO_REPLICA_TEST_URI` enables an isolated test that creates and drops a random database. No live MongoDB replica-set, failover, concurrency, load, sharded-index or actual Brevo tests have run here. Mocks cannot prove database ordering or server expressions. Final acceptance remains pending.


### Driver-compatibility verification

Owner logout no longer passes the unsupported `maxTimeMS` keyword to Motor `update_one`; its deadline is client-side only. Static tests check explicit collection-call signatures against the installed Motor version. Scripted loopback wire tests exercise the actual Motor driver for both owner and user logout, including majority-write options, result/error mapping and an owner timeout. The server responses are synthetic: these tests do not evaluate MongoDB predicates, emulate replica-set consistency, prove actual revocation or cover failover. Real isolated replica-set tests remain required.


### Unverified follow-up source

Cleanup constructor rejects malformed or excessive interval/batch parameters. Hosted disposable single-node replica run [52879872911](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52879872911) passed gated guard, cleanup/login, cleanup/logout and reset/login interleavings, plus one concurrent reset/transfer scheduling. Tests do not prove all interleavings, multi-node failover or cancellation of a request already authorized. See [SAFE_AUTHORIZATION_DESIGN.md](SAFE_AUTHORIZATION_DESIGN.md) for a proposed in-flight policy; it is not implemented.

## Disposable replica load and election checks

Hosted run 52904797430 exercised four bounded workers with 180 stale and 20 fresh synthetic sessions during one planned three-node primary election. Follow-up bounded passes confirmed every stale fixture was revoked once and fresh fixtures stayed intact; uncertain interrupted batches were not assumed to have failed. This small test is not a capacity benchmark or evidence about partitions, rollback, crashes, sharding or deployed indexes. Hosted single-node run 52904879983 also inspected execution statistics on a 30-user fixture and verified no account session field has a TTL index. It does not establish a production query plan or sharding compatibility; the user query can scan account records and the owner selection targets the singleton ID. Deployment-specific explain plans, shard routing, data sizes and performance still need evaluation.

## Session comparison collation (partial hardening)

User and owner guard touch writes, their logout writes, and the separate user
profile read explicitly request MongoDB `simple` collation. On a disposable
single-node replica, synthetic case-only session changes under case-insensitive
collection defaults were rejected; live cases and Motor wire tests passed in
[run #53139185548](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53139185548).
This does not audit other auth/transaction predicates, production collation,
indexes, migrations, multi-node partitions, or eliminate in-flight race windows.
A changed collation can affect index eligibility and query plans; review and
measure the actual deployment before rollout.
