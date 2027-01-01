# Firangi Phase 09 — rate limiting

The API contains a MongoDB-backed sliding-window limiter and FastAPI guard helper. Current signup, verification, resend, login, transfer, password-reset and owner-auth paths use action-specific guards; authenticated integrity, profile, math and currently disabled agent routes also use guards. Signup, resend, transfer, reset and owner OTP issuance have additional server-time cooldowns where applicable. See `app/routes/` for the exact ordering: request validation can precede limits, and not every route or unauthenticated request has an IP guard. Billing routes and agent execution are not implemented. Live Mongo checks use disposable replicas and synthetic queues, not a deployed proxy or provider. Invalid-body/IP throttling and broader abuse controls remain pending. See [SIGNUP.md](SIGNUP.md).

## Initial policies

These conservative defaults in `app/core/rate_limiter.py` need tuning after testing and must not be treated as Brevo or Gemini account-wide limits.

| Action key | Per IP | Per email |
|---|---:|---:|
| `integrity_challenge` / `integrity_check` (separate buckets) | 60 / 15 minutes | 20 / 15 minutes |
| `owner_login` / `login` (separate buckets) | 20 / 15 minutes | 5 / 15 minutes |
| `otp_send` | 20 / hour | 3 / hour |
| `otp_verify` | 50 / 15 minutes | 15 / 15 minutes |
| `code_redeem` | 30 / 15 minutes | 5 / 15 minutes |
| `agent` / `math` / `profile` (separate buckets) | 120 / minute | 60 / minute |

Each action has separate buckets. A request consumes the IP bucket first, then its canonicalized email bucket. When the helper is called directly, invalid email still consumes an IP attempt; current HTTP routes validate input before invoking it. Since the two buckets are separate MongoDB documents, a denied or failed email check can conservatively consume an IP attempt; the pair is not an all-or-nothing transaction. Lowering a limit takes existing events into account; increasing a window cannot recover timestamps already pruned under the old window, so policy changes require a coordinated rollout. Guarding must happen before password hashing, OTP/email dispatch, code redemption, or Gemini calls. OTP verification has separate per-code attempt controls. Signup resend, password reset, session transfer and owner email OTP issuance use separate 60-second MongoDB cooldowns and their send attempts also share the `otp_send` buckets where the routes call it. The current Brevo transport also has an explicitly configured hourly/daily shared-database attempt cap; it covers only clients sharing that database and configured guard. It is not a discovered or account-wide provider quota. See [MAIL_SEND_BUDGET.md](MAIL_SEND_BUDGET.md). External senders or other databases can still exhaust provider quota.

## Future route integration

Other routes should call `await enforce_rate_limit(request, action, email=...)` and stop on its error before sensitive work. For authenticated `/agent/*` requests, derive the email from an already verified active session, **not** from request body or headers. Unauthenticated/invalid-token traffic also needs an independently designed pre-auth IP guard. Treat stored email/IP metadata as sensitive even though this limiter stores only keyed bucket hashes.

- With `APP_SIGNING_SECRET` configured, the application creates the limiter after MongoDB startup; it uses that server secret with HMAC domain separation. With the secret absent, the guard returns **503**, not an unlimited fallback. Use a strong, shared secret across instances; uncoordinated key rotation resets/splits buckets and needs an operational rollout plan. Never put this secret in Android or logs.
- The helper reads only `request.client.host`; however, the ASGI server can rewrite that value from forwarding headers before the helper sees it. The container explicitly starts Uvicorn with `--no-proxy-headers`, so it uses the socket peer even if a loopback client sends `X-Forwarded-For`; users behind a proxy then share the proxy's IP bucket. Loopback tests verify Uvicorn's explicitly configured trusted/untrusted peer behavior, and hosted container smoke run 52886318915 checked that the running server has `--no-proxy-headers`. This is not a production proxy test. If per-client IPs are needed, deploy a private origin, configure the server to trust only the exact authenticated proxy peers, have the edge strip and replace incoming headers, and verify the full chain and bypass prevention in the actual deployment. Never trust wildcard peers or arbitrary forwarding headers. This default change can make existing proxy clients share a conservative bucket and cause 429s; tune only after the deployment trust boundary is verified.
- A blocked request gets HTTP **429** with a `Retry-After` header. Invalid inputs get 400; an unconfigured or unavailable limiter gets **503**. A timeout or uncertain write fails closed and may have consumed an attempt. Database errors, email, IP and bucket inputs are not included in the response or deliberately logged by the limiter.

## Storage and limitations

Request limiter buckets in `rate_limit_windows` use an `_id` keyed HMAC of action, scope and normalized subject, plus event timestamps and TTL metadata; they do not store raw email or IP. Shared mail-attempt buckets use fixed installation-wide identifiers in the same collection and do not include addresses. These identifiers are pseudonymous, not anonymous. The atomic per-bucket MongoDB update uses server `$$NOW`, prunes timestamps outside the rolling window, conditionally adds an event, and refreshes expiry. TTL cleanup is asynchronous; the update's timestamp predicate enforces the actual window. MongoDB 4.2+ pipeline updates and a timezone-aware Motor client are required.

No Redis or local fallback is used. MongoDB/index unavailability makes guarded requests fail closed; retries that might duplicate an uncertain write are avoided. TTL cleanup and bounded events per bucket do not bound the number of distinct buckets under a distributed attack. Capacity monitoring, provider-wide budgets, edge/network protection and user recovery flows remain necessary.

Tests include a fake store for sliding behavior, concurrent requests, key privacy, HTTP guard responses and failure handling. The fake does not execute MongoDB aggregation. An optional live test requires `MONGO_TEST_URI` for an **isolated test deployment**; it creates and drops a randomly named `firangi_phase09_test_*` database. Hosted disposable single-node replica integration tests have passed, including shared OTP send limits (run 52879872911); this does not establish multi-node failover or production proxy behavior.

### Majority-write election behavior

The MongoDB limiter explicitly requests majority write concern for each bucket update. A timeout or write-concern error remains an unknown outcome and returns unavailable, not an allowed decision; the separate IP and email writes are still not a transaction. This increases latency and can reduce availability without a voting majority; clock synchronization, server load and deployment policy remain important. A scripted-wire test checks the actual Motor command and error handling. The optional three-node, loopback-only disposable CI failover job exercises a full email bucket before, during and after one planned election. It does not model network partitions, replica rollback, process death, concurrent key rotation, edge limits or a real deployment. Hosted manual run 52899658549 passed this job on a disposable three-node replica; this is not production failover verification.

### Current route inventory change detector

`ROUTE_ABUSE_INVENTORY.md` lists the current source policy and uncovered routes.
A backend test fails when a business APIRoute method/path/handler changes until
reviewed. It is only an inventory change detector, not enforcement and not a
substitute for behavioral or deployed-edge tests. Future endpoint policy remains
pending.


The internal reference NGINX peer limiter and its significant deployment limitations
are described in `EDGE_PROXY_REFERENCE.md`. It is not a deployed edge control or
a trusted-client-IP solution behind a load balancer.
