# Experimental Supabase Android user authentication

**Debug-only, not production.** An opt-in debug build (`firangiSupabaseMode=true`)
uses the project URL and publishable key in `supabase/project.public.json` for
direct Supabase Auth email/password signup, email-code verification, sign-in,
user session checks and sign-out. The ordinary debug mode and all release
builds retain the legacy shell. This does not remove MongoDB or replace the
legacy server, implement owner access, migrate plans/billing, enforce the old
single-session/ban rules, or provide general automation.

The direct client uses HTTPS, Android's system CA trust and hostname verification,
restricts calls to the configured `*.supabase.co` host, disables redirects and
request retry, and sends only the publishable key. **Unlike the legacy backend
client it does not pin certificates.** No service-role key, database password,
owner password, raw token or request body is intentionally logged. The user
access token is stored in separate Keystore-backed preferences; refresh tokens
are not stored or used. Once an access token expires the user must sign in again.
Sign-out removes the local token even if the provider is unreachable; server
sign-out cannot be guaranteed in that case, and an already-issued access token
may remain valid until its expiry. A password/OTP or session request can finish
after a timeout; do not assume it did not happen or blindly retry. Managed-memory
strings and copies in the keyboard cannot be securely erased.

The Supabase dashboard must have email/password signup and confirmation enabled.
To use the app's code entry, configure its confirmation email template to
include `{{ .Token }}` and verify actual delivery with a disposable user. This
app does not follow Supabase email confirmation links and cannot verify actual
project settings. Default email limits and redirect configuration vary. Run
`supabase/firangi_fresh_setup.sql` once in the correct fresh project before
creating users; it creates the profile trigger but is not itself an auth
integration. Do not run it again or delete data to resolve errors.

The debug-only entry screen offers user sign-in, signup, resend and verification,
plus existing manual local tools. It never declares an owner from email or
client metadata. Server-backed profile/math/owner/agent/payment capabilities
are not wired to the new session. No account password or profile name, mobile
or age is created by this app beyond what Supabase Auth requires. Password reset,
refresh, independent rate limits, real device and real project tests remain
pending. Do not use real or sensitive data until independently reviewed.

[Debug APK build #53310296793](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53310296793)
passed at `f41b619`. [Opt-in smoke run #53311092170](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53311092170)
passed 16 synthetic API 35 cases, including actual mode launch; its only code
change after the APK commit was a test waiting for the UI to finish loading.
The first smoke run #53310299650 failed on that timing assertion. The normal
mode regression [#53310302323](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53310302323)
passed 161 cases. Synthetic instrumentation uses a loopback TLS server and test
certificates, not the user's Supabase project or actual email. The debug build is signed with
a temporary debug key and is not a release. No guarantee of production security,
physical-device behavior, email delivery or compatibility with unverified
Supabase configuration is made.
