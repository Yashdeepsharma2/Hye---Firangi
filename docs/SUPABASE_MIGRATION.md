# Supabase migration — in progress, not connected

The legacy backend still uses MongoDB. An opt-in debug-only Android Supabase
user-auth integration is described in `docs/SUPABASE_ANDROID_AUTH.md`; it does
not connect the rest of the backend or provide owner access. The project URL and **publishable**
key supplied by the owner are stored as public configuration in
`supabase/project.public.json`. These are not database or dashboard passwords;
no provider request is made when the file is loaded. Independently verify the
project before use and never put secret keys or credentials in that file.

A disconnected Supabase Auth component (`backend-api/app/services/supabase_auth.py`) is a first migration
step, **not a new API, deployment, replacement database, or working app login**.
It provides bounded, non-retrying signup, sign-in, email-code verification and
provider-side user lookup using a Supabase publishable key. It does not issue
Firangi sessions, read or write Supabase tables, assign owner privileges, store
profiles, implement refresh/logout/reset, enforce the existing rate/session
policies, or run automatically. Responses and secrets must never be logged.
Email confirmation must be enabled and the provider's email template must be
configured for a compatible OTP flow; a provider success is not proof of email
delivery. A signup that times out or unexpectedly returns a session may already
have created an account; inspect provider state before any retry. Supabase
access tokens expire; this component discards the returned refresh token and is
not a complete session lifecycle.

Forty-four synthetic HTTP/configuration tests and local SQL role tests have run;
no Supabase project, real email,
production identity, database, Android login or owner account has been changed
or verified. The URL and publishable key must come from the **correct project**;
never embed a secret/service-role key or database password in an APK. Avoid
pasting secrets into chat or committing them. The previously shared database and
owner credentials should be rotated/revoked, even if MongoDB is abandoned.

## Cutover prerequisites

1. The owner requested a fresh project without data migration and will run SQL
   manually. The minimal `supabase/firangi_fresh_setup.sql` creates profiles and
   an empty private owner record; it has only local PGlite/role tests, not tests
   against the actual project. The old cluster has not been deleted.
2. Define remaining PostgreSQL schemas and least-privilege RLS for sessions,
   owner records, rate limits, catalog, releases and other live data. Audit all
   existing Mongo-backed code, including atomic operations, unique constraints,
   expiration, mail budgeting and production maintenance. Replace and test each
   behavior, not just package names or connection strings. The SQL foundation
   does not yet create those additional tables or replace their behavior.
3. Design signup, verified email, password reset, refresh/revocation,
   concurrency/single-session behavior, rate limiting and recovery. The current
   Android client assumes Firangi-specific routes and token responses and does
   not yet use Supabase Auth. Its last debug APK has no configured backend URL.
4. Assign the owner only through an independently controlled server-side or
   database-admin operation bound to a verified immutable Supabase user ID. Never
   trust client-controlled metadata, an email string, or the publishable key for
   owner authorization. Do not automatically reuse the previously shared owner
   password. Verify privilege separation and negative cases.
5. Deploy and verify the backend/API transport, HTTPS origin, public certificate
   pins, Android integration and real device/email scenarios. Test SQL/RLS and
   race/failure paths with disposable projects and data, then plan an approved
   cutover. Only after full replacement and data verification should MongoDB
   dependencies, infrastructure and credentials be decommissioned.

Locally: `PYTHONPATH=backend-api .venv/bin/python -m pytest -q backend-api/tests/test_supabase_auth_migration.py`.
