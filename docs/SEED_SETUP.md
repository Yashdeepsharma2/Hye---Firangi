# Firangi Phases 06–07 — initial database seed

The seed is an **explicit administrative command**, not part of API startup. It initializes one owner record, default app settings, an unpublished release placeholder, and missing plan defaults. Authentication, quota enforcement, payments, and the updater are not implemented by this seed.

## Before running

1. Use an isolated test MongoDB deployment first. Explicitly set `MONGO_URI` with a database path and independently set `SEED_TARGET_DATABASE` to the **exact same** database name. The CLI now refuses implicit defaults, empty/mismatched names, internal `admin`/`config`/`local` databases, and ambiguous paths before opening a connection. Names must start with an ASCII letter and contain only letters, digits, `_` or `-` (maximum 48 characters). This confirmation does not prove the host or cluster is correct. Independently verify target cluster identity and authenticated TLS, require operator approval and a verified backup before any non-disposable seed; do not seed a production environment until deployment, security and owner recovery are independently approved. The bootstrap account needs permission to create indexes and write the target collections.
2. Supply `OWNER_EMAIL` and a strong, unique `OWNER_INITIAL_PASSWORD` via a protected environment or ignored root `.env` file. The initial password must be at least 12 characters after trimming leading/trailing whitespace (and at most 1024 UTF-8 bytes). Never commit it, paste it into chat, or put it directly in a shell command/history. The owner email is normalized and the password is stored only as an Argon2id hash.
3. Optionally set `OWNER_EMAIL_2FA_ENABLED=true` to require email OTP for owner login on initial seed, `OWNER_ALERT_EMAIL` (defaults to the owner email), `DEFAULT_GEMINI_MODEL`, `UPI_ID`, and `UPI_QR_IMAGE_URL`. UPI fields default to empty; don't configure payment details until they are verified. A QR URL must use HTTPS and contain no credentials. The default model identifier is a placeholder configuration choice: verify model availability and pricing before enabling any AI features.
4. Install the backend dependencies. From the repository root:

   ```sh
   cd backend-api
   ../.venv/bin/python -m app.db.seed
   ```

The command loads the root `.env` if present; environment variables take precedence. It connects to MongoDB and creates the required indexes before writing records. It reports only which categories were inserted, not credentials or document contents. Use a test deployment until the live tests and production security reviews are complete.

## What is created

- `owner_config`, `_id: primary`: normalized `email`, Argon2id `password_hash`, `alert_email`, `is_owner: true`, `unlimited_quota: true`, initial `email_2fa_enabled`, and creation timestamp. The quota flags are metadata only; experimental owner login is described in [OWNER_LOGIN.md](OWNER_LOGIN.md), Phase 20 adds a separate owner guard; unlimited quota bypass is not implemented. The initial 2FA flag defaults to false and is not changed on reseed.
- `app_settings`, `_id: global`: Firangi display name, “Hey Firangi” wake phrase, configured Gemini model, optional UPI values, maintenance disabled, strict single-session flag enabled, and creation timestamp. Production HTTP maintenance enforcement is separate from health status; see `HEALTH_AND_LOGGING.md`. Strict single-session behavior has separate route-specific guards and limitations.
- `app_releases`, `version_code: 0`: an **unpublished draft**, with no download URL or expected hashes and minimum version zero. It is not an official APK. Future updater code must ignore drafts and validate official release metadata.
- `plans`, `plan_id: starter`, `pro`, `ultra`, and `owner`: inactive initial records and planning quotas described in [PLAN_LIMITS.md](PLAN_LIMITS.md). Owner is non-public and owner-only; the seed refuses an existing owner plan that lacks these restrictions. No quota or access enforcement is implemented yet.

Each write uses an insert-only upsert. Existing password hashes, owner alerts, settings, release records, prices and quotas are never overwritten on rerun. A different owner identity, invalid primary owner, or unexpected legacy owner record stops the seed rather than creating/replacing an owner. Do not run concurrent manual owner changes during bootstrap. The separate writes are not a transaction: if a later write fails, fix the cause and rerun; existing successful inserts are preserved.

After successful initial setup, remove `OWNER_INITIAL_PASSWORD` and the seed-only target confirmation from the temporary environment/secret store used for seeding, revoke temporary bootstrap privileges and verify the configured owner identity without printing credentials or hashes. An idempotent rerun for the same owner does not require the initial password and does not rotate it; a secure owner credential rotation procedure remains future work.

## Verification

`PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_seed.py` runs unit tests. The optional live integration test requires `MONGO_TEST_URI` for an isolated test deployment and creates/drops a randomly named `firangi_phase06_test_*` database. Never use production credentials for that test. Disposable single-node replica seed, idempotency, synthetic partial-failure recovery and conflict tests passed in hosted run 52812995194. This is not production bootstrap approval or failover verification.

## Controlled bootstrap checklist

- Record the named operator, approved change window and immutable target cluster identifier outside the command. Use restricted connectivity and a temporary least-privilege bootstrap identity; do not rely on an unchecked URI or shell prompt to identify a deployment. Verify the target independently, and test restoration of a protected backup before touching existing data.
- Stop concurrent bootstrap or owner configuration changes. Provision the verified initial owner email, a unique bootstrap password and initial email-2FA setting through the approved secret manager. Do not put secrets in shell arguments, Git, CI logs, tickets or chat. Verify mailbox and delivery only with an approved controlled account; queue acceptance is not proof of delivery.
- Set the explicit URI and separate matching target confirmation in the ephemeral operator environment. Run the documented seed command once. A timeout or failure can leave partial writes: inspect sanitized status and relevant counts using approved tooling, investigate, and only then rerun against the same verified target. Never change, delete or reseed an existing owner to work around a conflict.
- Verify exactly one intended primary owner, preserved owner identity on an idempotent rerun, expected inactive plans and unpublished draft release. Do not output password hashes, raw URI or tokens. Confirm login and role isolation with disposable data first. Reseeding does **not** change credentials or enable 2FA on an existing record.
- Remove bootstrap secrets and target confirmation, terminate the temporary process, revoke temporary database privileges, record sanitized results and assign an owner for incident response. A lost password or owner conflict has no approved self-service recovery; isolate access and escalate to a separately reviewed, tested administrative recovery procedure. Do not use direct database edits or repeat seeding as an improvised rotation method. Production deployment, real provider, recovery and independent review remain pending.
