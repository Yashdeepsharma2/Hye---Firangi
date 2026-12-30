# Firangi Phases 06–07 — initial database seed

The seed is an **explicit administrative command**, not part of API startup. It initializes one owner record, default app settings, an unpublished release placeholder, and missing plan defaults. Authentication, quota enforcement, payments, and the updater are not implemented by this seed.

## Before running

1. Start an isolated MongoDB instance or choose the intended database via `MONGO_URI`. Back up existing data and confirm the target before running. The bootstrap account needs permission to create indexes and write the target collections.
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
- `app_settings`, `_id: global`: Firangi display name, “Hey Firangi” wake phrase, configured Gemini model, optional UPI values, maintenance disabled, strict single-session flag enabled, and creation timestamp. Enforcement of the flags is future work.
- `app_releases`, `version_code: 0`: an **unpublished draft**, with no download URL or expected hashes and minimum version zero. It is not an official APK. Future updater code must ignore drafts and validate official release metadata.
- `plans`, `plan_id: starter`, `pro`, `ultra`, and `owner`: inactive initial records and planning quotas described in [PLAN_LIMITS.md](PLAN_LIMITS.md). Owner is non-public and owner-only; the seed refuses an existing owner plan that lacks these restrictions. No quota or access enforcement is implemented yet.

Each write uses an insert-only upsert. Existing password hashes, owner alerts, settings, release records, prices and quotas are never overwritten on rerun. A different owner identity, invalid primary owner, or unexpected legacy owner record stops the seed rather than creating/replacing an owner. Do not run concurrent manual owner changes during bootstrap. The separate writes are not a transaction: if a later write fails, fix the cause and rerun; existing successful inserts are preserved.

After successful initial setup, remove `OWNER_INITIAL_PASSWORD` from the environment/secret store used for seeding. An idempotent rerun for the same owner does not require the initial password and does not rotate it; a secure owner credential rotation procedure remains future work.

## Verification

`PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_seed.py` runs unit tests. The optional live integration test requires `MONGO_TEST_URI` for an isolated test deployment and creates/drops a randomly named `firangi_phase06_test_*` database. Never use production credentials for that test. Disposable single-node replica seed, idempotency, synthetic partial-failure recovery and conflict tests passed in hosted run 52812995194. This is not production bootstrap approval or failover verification.
