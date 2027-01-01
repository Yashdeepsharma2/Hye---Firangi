# Firangi Phase 10 — health, errors, and application logs

## `GET /health`

The endpoint reads `app_settings` and the latest **published** `app_releases` record from MongoDB. Example response before an official release is published:

```json
{"status":"ok","uptime_seconds":42,"maintenance":false,"min_required_version":null}
```

- Uptime is seconds since successful API startup, measured with a monotonic clock. Each API process has its own uptime.
- `maintenance` comes from the global settings record. When true, status is `maintenance` but HTTP status remains 200. Separately, the production HTTP maintenance middleware described below blocks new non-exempt requests; `/health` itself is not the enforcement mechanism.
- The minimum version comes from the highest-version published release with valid metadata; unpublished drafts are ignored. If no published release exists, the minimum is `null`, not an assumed official release. Release metadata validation does not prove APK origin or signature.
- Missing/invalid settings, invalid published release metadata, an unavailable database, or a read timeout returns HTTP 503 `HEALTH_UNAVAILABLE`. The two asynchronous reads are grouped: if either fails or the request is cancelled, the sibling task is cancelled and awaited. A cancelled driver task does not guarantee that an already-issued database operation stopped on the server. The explicit seed creates the settings and an unpublished draft. If MongoDB is unavailable at startup, the API itself cannot start.

This is an operational status endpoint, not a payment, quota, SMTP, Gemini, or complete deployment readiness check. It is currently public and exposes maintenance and version information; evaluate network access and monitoring needs before deployment.

## Production maintenance policy

In `APP_ENV=production`, every new HTTP request except exact `GET /health`,
`POST /auth/logout` and `POST /owner/logout` reads `app_settings/global` from
the primary with majority read concern. A true flag, missing/malformed record,
read error or timeout produces the same generic no-store 503 before route/body
processing; no database details or request body are exposed. A false flag allows
the usual authentication and route guards to run. Logout exceptions still
require their normal active user/owner session and may themselves fail if the
database is unavailable. Health is status only. Development intentionally does
not enforce this gate; production cannot opt out via configuration.

This adds a database read and up to two seconds' wait to most production requests;
assess database capacity and edge load protection before deployment. It is not a
cancellation barrier: requests admitted before a transition may complete afterward.
A majority read is not proof of a linearizable or globally synchronized cutover;
operator changes must be majority acknowledged and mixed-version workers,
in-flight jobs, secondary services and caches require a coordinated maintenance
procedure. WebSockets, background jobs and future non-HTTP routes are not covered.
No administrative switch UI exists. A timeout cancels local waiting, not
necessarily the server operation. Restore, failover, partitions and actual hosting
remain to be tested. Unit/ASGI tests cover fail-closed behavior, exact exemptions,
correlation/no-store and in-flight behavior; a disposable replica test checks
majority-written transitions and real HTTP middleware without an external proxy.

## Structured error response

Errors return a generic JSON shape with a server-generated request ID (the incoming request ID header is not trusted):

```json
{"error":{"code":"INVALID_REQUEST","message":"The request contains invalid data.","request_id":"generated-uuid"}}
```

The same ID is in `X-Request-ID`. Validation details, request bodies, exception messages, and arbitrary HTTP error details are not echoed. Known rate-limit/health codes are mapped to safe messages; an HTTP 429 preserves a valid `Retry-After`. Other headers are intentionally limited to a small safe allowlist. Future auth/billing phases must explicitly add their required safe error codes and tests rather than assuming arbitrary exception details are returned.

The application middleware overrides `Cache-Control` with `no-store` and adds `Pragma: no-cache` to every HTTP response it sends, including validation, authorization and unexpected errors. This reduces ordinary intermediary/browser caching but cannot erase already stored copies, control a misconfigured reverse proxy, stop logging or prevent client screenshots. Audit all deployment infrastructure and client storage separately. An internal reference proxy and its synthetic limits are described in `EDGE_PROXY_REFERENCE.md`; they are not evidence about a chosen deployment. The math endpoint's body timeout, oversized body and unsupported media type return generic 408, 413 and 415 codes respectively.

Current auth and integrity JSON-model routes have bounded request intake before parsing; scope, limits and limitations are documented in [REQUEST_BOUNDS.md](REQUEST_BOUNDS.md). These are not edge/proxy protections.

## Optional one-shot health probe

`HEALTH_PROBE_REFERENCE.md` describes an opt-in process that returns sanitized
health/maintenance/unavailable status. `HEALTH_WATCH_REFERENCE.md` describes a
separate optional webhook watcher. Neither is scheduled or deployed; local
fixtures do not establish real uptime or notification delivery.

## Logging and privacy

The `firangi` application logger emits JSON with only timestamp, level, an allowlisted event/error code, status, and valid request ID. Unrecognized extras, nested metadata, raw message text, and exception details are omitted, so OTPs, passwords, SMTP/Gemini keys, tokens, UTRs, and request bodies are not deliberately recorded by this logger. This is data minimization, not a general-purpose redactor for arbitrary logs. Future code must use the safe logger and must not log secrets elsewhere.

The Docker command disables Uvicorn access logs; the documented local command also uses `--no-access-log`. This **does not control** startup logs, other Python loggers, reverse proxies, cloud platforms, SMTP/provider logs, observability agents, or crash reporters. Configure and audit those separately; do not place credentials in URLs. A response that fails after streaming has already begun cannot be replaced with JSON; the middleware raises a sanitized error so the server can terminate the stream.

Unit tests simulate settings, release records, database failures, validation failures, HTTP errors and secret-bearing log records. A loopback Uvicorn test additionally checks synthetic canaries in request paths, query strings, headers, bodies and exceptions, including failure after streaming starts, against the application formatter and Uvicorn error logging with access logging disabled. It is not a review of actual host, proxy, third-party or collection logs. A real MongoDB health test is opt-in via `MONGO_TEST_URI` using a randomly named temporary test database; it has not run in the current environment. Never use production credentials for this test.

## Lifespan shutdown

Shutdown attempts each initialized service's close in dependency order, even when an earlier close fails, then closes the Mongo client. A cleanup failure is reported without the original exception text; cancellation is propagated after remaining close attempts. A hung service, repeated cancellation, forced process termination and uncertain in-flight SMTP/database work are not made reliable by this mechanism. The mail queue is still volatile and not a durable outbox. Synthetic tests cover a partial startup failure, close failures, cancellation and Mongo cleanup; real shutdown and provider/database behavior remain unverified.
