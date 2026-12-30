# Firangi Phase 10 — health, errors, and application logs

## `GET /health`

The endpoint reads `app_settings` and the latest **published** `app_releases` record from MongoDB. Example response before an official release is published:

```json
{"status":"ok","uptime_seconds":42,"maintenance":false,"min_required_version":null}
```

- Uptime is seconds since successful API startup, measured with a monotonic clock. Each API process has its own uptime.
- `maintenance` comes from the global settings record. When true, status is `maintenance` but HTTP status remains 200. The endpoint **does not enforce maintenance** or block other routes; an enforcement guard is future work.
- The minimum version comes from the highest-version published release with valid metadata; unpublished drafts are ignored. If no published release exists, the minimum is `null`, not an assumed official release. Release metadata validation does not prove APK origin or signature.
- Missing/invalid settings, invalid published release metadata, an unavailable database, or a read timeout returns HTTP 503 `HEALTH_UNAVAILABLE`. The explicit seed creates the settings and an unpublished draft. If MongoDB is unavailable at startup, the API itself cannot start.

This is an operational status endpoint, not a payment, quota, SMTP, Gemini, or complete deployment readiness check. It is currently public and exposes maintenance and version information; evaluate network access and monitoring needs before deployment.

## Structured error response

Errors return a generic JSON shape with a server-generated request ID (the incoming request ID header is not trusted):

```json
{"error":{"code":"INVALID_REQUEST","message":"The request contains invalid data.","request_id":"generated-uuid"}}
```

The same ID is in `X-Request-ID`. Validation details, request bodies, exception messages, and arbitrary HTTP error details are not echoed. Known rate-limit/health codes are mapped to safe messages; an HTTP 429 preserves a valid `Retry-After`. Other headers are intentionally limited to a small safe allowlist. Future auth/billing phases must explicitly add their required safe error codes and tests rather than assuming arbitrary exception details are returned.

## Logging and privacy

The `firangi` application logger emits JSON with only timestamp, level, an allowlisted event/error code, status, and valid request ID. Unrecognized extras, nested metadata, raw message text, and exception details are omitted, so OTPs, passwords, SMTP/Gemini keys, tokens, UTRs, and request bodies are not deliberately recorded by this logger. This is data minimization, not a general-purpose redactor for arbitrary logs. Future code must use the safe logger and must not log secrets elsewhere.

The Docker command disables Uvicorn access logs; the documented local command also uses `--no-access-log`. This **does not control** startup logs, other Python loggers, reverse proxies, cloud platforms, SMTP/provider logs, observability agents, or crash reporters. Configure and audit those separately; do not place credentials in URLs. A response that fails after streaming has already begun cannot be replaced with JSON; the middleware raises a sanitized error so the server can terminate the stream.

Unit tests simulate settings, release records, database failures, validation failures, HTTP errors and secret-bearing log records. A real MongoDB health test is opt-in via `MONGO_TEST_URI` using a randomly named temporary test database; it has not run in the current environment. Never use production credentials for this test.
