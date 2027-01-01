# Firangi MongoDB collections and indexes

Phase 03 implements a Motor client, application lifecycle, and the indexes below. Phases 06–07 add an explicit bootstrap for owner configuration, app settings, an unpublished release, and inactive plan defaults; see [SEED_SETUP.md](SEED_SETUP.md). Phase 08 adds storage record validation; see [DATA_MODELS.md](DATA_MODELS.md). Phase 11 adds signup initiation; most other routes and write paths remain unimplemented. The API requires a reachable MongoDB instance at startup; index-creation errors prevent startup.

| Collection | Indexes |
|---|---|
| `users` | `email` unique; `unverified_expires_at` partial TTL (only `email_verified: false`) |
| `owner_config` | `email` unique |
| `plans` | `plan_id` unique |
| `plan_orders` | `order_id` unique; `user_email`, `status`, and `purchased_at` separately |
| `activation_codes` | `code_hash` unique; `status` |
| `email_otps` | `email` + `purpose`; TTL on `expires_at` with `expireAfterSeconds: 0` |
| `usage_logs` | `user_email` + `created_at` |
| `agent_usage` | `user_id` + `created_at`; TTL on `expires_at`; `_id` request UUID for duplicate detection (prototype not wired to routes) |
| `tamper_events` | `created_at` and `user_email` separately |
| `app_releases` | `version_code` unique |
| `security_nonces` | `expires_at` TTL with `expireAfterSeconds: 0`; unique digest in MongoDB's default `_id` index |
| `rate_limit_windows` | `expires_at` TTL with `expireAfterSeconds: 0`; keyed bucket digest in MongoDB's default `_id` index |
| `app_settings` | Singleton uses MongoDB's default unique `_id` index |

Index creation is idempotent when the existing definitions match. Existing duplicate values, conflicting indexes, or insufficient permissions can cause startup failure; resolve those issues deliberately before deploying. Unique single-field indexes are not a substitute for required-field schema validation.

## Email and OTP requirements

Storage models normalize emails during validation; future write **and lookup** paths must use consistent normalization before interacting with `users`, `owner_config`, or other email fields. The unique indexes compare stored values; they do not normalize input automatically. Signup applies this normalization; login and other future routes must do the same. See [SIGNUP.md](SIGNUP.md) for expiry, recovery and write-consistency caveats.

OTP `expires_at` values must be stored as UTC BSON dates. MongoDB TTL cleanup is asynchronous and may be delayed; any OTP verification implementation must independently reject expired records at read time. TTL does not enforce attempt limits or single use.

## Connection and testing

`MONGO_URI` chooses the database in the URI, or `firangi` when no database is specified. Startup pings MongoDB and creates indexes with bounded retry on connection failures; a failed startup closes the client. Motor handles connection pool reconnection after startup, but application code must still handle failed operations and should not blindly retry writes with uncertain outcomes.

Unit tests use fakes. To run the optional live integration test against an isolated test deployment, set `MONGO_TEST_URI` and run `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_mongo.py`. The test creates and drops a randomly named `firangi_phase03_test_*` database; use test-only credentials with appropriate permissions, never a production deployment. This live test is skipped if the variable is absent.

Phase 70 adds the experimental `agent_usage` indexes and disconnected usage store. TTL cleanup is asynchronous; account deletion, accurate billing and quota enforcement are not implemented. See [AGENT_RESOURCE_PRIMITIVES.md](AGENT_RESOURCE_PRIMITIVES.md).

Motor is used as requested for Phase 03. Its upstream deprecation means a migration to PyMongo's async API should be planned before production; do not assume driver support will remain unchanged.


Phase 28 adds `integrity_nonces` with an expiry TTL and Phase 29 adds `tamper_events` subject/time and expiry TTL indexes. TTL cleanup is asynchronous; only nonce expiry predicates enforce validity. The new events use pseudonymous subject digests and a 30-day expiry target. Disposable replica tests have exercised the configured TTL indexes and asynchronous cleanup, not production retention. See [INTEGRITY_BACKEND.md](INTEGRITY_BACKEND.md) and the [internal privacy review](INTEGRITY_EVENT_PRIVACY_REVIEW.md); independent privacy approval and deployment/backup retention verification remain pending.
