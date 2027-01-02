# Fresh Supabase setup (experimental)

`firangi_fresh_setup.sql` creates a **minimal** new Supabase Auth/profile
foundation: a per-user profile, a trigger for future Supabase Auth users, and
an initially empty private single-owner record. Passwords are managed by
Supabase Auth, never by this SQL file. It contains no connection string, keys,
email, password or sample users. It does **not** delete your MongoDB cluster.

## Run once in a new Supabase project

1. Choose the correct new project. In its dashboard open **SQL Editor**, paste
   the contents of `firangi_fresh_setup.sql`, and run it **once**, before
   creating users. The script is transactional; an existing Firangi schema or
   object causes it to fail instead of silently replacing data. If it fails,
   stop and inspect the error; do not drop existing tables to make it pass.
2. In Authentication settings, enable email/password signup and email
   confirmation. Configure the confirmation email's OTP template and reliable
   SMTP delivery if email codes are desired; review redirect URLs, rate limits
   and password policy. Supabase's default email template and delivery limits may
   differ. SQL does not configure, verify, or send email.
3. Create the owner through Supabase Auth using a new strong password (the
   password previously shared in chat is exposed and must not be reused).
   Verify the email and independently confirm the correct user's UUID in the
   Auth dashboard. Never trust signup metadata or a self-declared email as owner.
4. To record the owner, run the following **separately in the SQL Editor**,
   replacing the illustrative UUID with that verified user's actual Auth UUID.
   Do not paste an owner password, token or service key into SQL:

   ```sql
   insert into firangi_private.owner_account (user_id)
   values ('00000000-0000-4000-8000-000000000000'::uuid);
   ```

   The illustrative UUID is not a real account; the foreign key prevents the
   insert unless the chosen Auth user exists. Only the SQL Editor/admin can
   insert this record. This record alone does **not** grant owner dashboard or
   server privileges: the owner authorization integration is still missing.
5. For mobile/backend configuration, use the project URL and **publishable**
   key in an appropriate app configuration. `project.public.json` records the
   public values you supplied for the isolated backend adapter; it does not
   activate a connection. Never put a secret/service-role key or database
   password in an APK or chat. An opt-in debug-only direct user-auth integration
   is described in `docs/SUPABASE_ANDROID_AUTH.md`. An opt-in debug APK was built
   in run #53310296793; real project/email tests are still required.

## Important limits

- This is only the Auth/profile foundation, **not a complete Firangi database or
  migration**. Catalog, billing, task state, permissions, rate limits, owner
  operations and server session/ban enforcement are not implemented by this SQL.
- No existing users are backfilled. Run it before creating accounts. If users
  already exist, stop and plan a reviewed backfill rather than deleting data.
- RLS lets a user read and edit only their own profile; it does not verify their
  claimed name, age, mobile number, or email. No client can write role/owner
  fields. Separate server-side authorization and production security review are
  still required.
- The legacy backend has not been switched from MongoDB. Running the SQL alone
  **will not update an existing APK**; the new debug-only Android login needs a
  configured build and a separately configured Supabase Auth email flow. See
  `docs/SUPABASE_MIGRATION.md` for integration and cutover work.
- The SQL passed local PGlite tests with synthetic Auth roles/users for the
  signup trigger, own-profile RLS, owner isolation and non-destructive rerun.
  Those stand-ins are not your actual Supabase project or all Supabase service
  configurations. Test using
  disposable accounts and verify RLS, email confirmation, login, revocation,
  owner separation and error paths before any real use.

## Local-only checks

```sh
npm install --prefix .local/pglite --no-audit --no-fund @electric-sql/pglite@0.6.4
node tests/supabase_fresh_schema.mjs
```

These tests install an isolated dev dependency in an ignored directory. They do
not connect to Supabase and do not verify real email delivery or app login.
