# Firangi

Firangi is a planned Android assistant. The app name is **Firangi**; its planned offline wake phrase is **“Hey Firangi”**, including pronunciation variants.

## Current status

Phases 01–11 provide the scaffold, supporting services and signup initiation; Phase 12 adds experimental OTP verification and initial session issuance; Phase 13 adds signup-only OTP resend with a cooldown and hourly cap; Phase 14 adds experimental password login with a single-session issuance lock; Phase 15 adds password-and-email-OTP session transfer; Phase 16 adds an experimental active-session dependency; Phase 17 adds current-session logout; Phase 18 adds experimental email-OTP password reset; Phase 19 adds experimental owner login with optional email 2FA; Phase 20 adds idle-session cleanup and an owner-only guard; Phases 21–25 add an experimental Android shell, secure-storage/networking source and JNI scaffold; Phases 26–30 add heuristic local integrity checks, an unattested backend metadata check, rejection alerts and a local lockout screen; Phases 31–35 add an experimental Android auth shell, session response handling and a permission dashboard; Phases 36–41 add setup-only accessibility, a user-scoped one-time notification task, no-frame screen-consent scaffolding and an experimental temporary overlay. Phases 42–45 add a draggable edge handle, animated glow and avatar **previews**, not an active voice assistant; Phases 46–50 add multilingual status/quick-chat previews, an experimental overlay suppression gate, opt-in feedback and local stop controls. Phases 51–55 add an experimental, user-confirmed local microphone self-test and inactive wake settings; there is **no wake model or continuous wake listening**. The sound-energy heuristic is not speech detection, and interruption handling is incomplete. See the [wake-word guide](docs/WAKEWORD_HEY_FIRANGI_GUIDE.md). Phases 56–60 add separately confirmed one-shot system on-device recognition and fixed TTS previews, plus a small typed, confirmed local-action grammar; provider privacy and Android behavior are unverified, and no speech-to-command or wake bridge exists. See [voice and local tools](docs/VOICE_AND_LOCAL_TOOLS.md). Phases 61–65 add a disconnected Gemini gateway, key-pool and action-schema experiment; `/agent/chat` and `/agent/step` authenticate and rate-limit but return 503 because attestation and quota guards are not implemented. No agent route calls a model or executes an action. See [agent experiment](docs/GEMINI_AGENT_EXPERIMENT.md). Phases 66–70 add isolated bounded context, bitmap preparation, study-math, recovery-advice and usage-record prototypes; none is integrated with agent routes or actual screenshot capture, and usage records do not enforce quotas. See [resource primitives](docs/AGENT_RESOURCE_PRIMITIVES.md). Phases 71–75 add synthetic tree/grounding and action previews, plus manual CAPTCHA guidance; no live accessibility collection, gestures, OCR or automatic CAPTCHA submission is enabled. See [automation preview](docs/AUTOMATION_PREVIEW.md). Phases 76–80 include disconnected task/risk simulations, privacy reminders and tests for the existing experimental scoped OTP heuristic; document and sharing workflows remain absent. See [task safety previews](docs/TASK_SAFETY_PREVIEWS.md). Phases 81–85 provide disconnected quota, token-binding and toy order previews only; no real payments, activation, redemption or quota enforcement. See [billing previews](docs/BILLING_PREVIEWS.md). Phases 86–90 add static non-purchasable plan examples, a Settings entry to existing owner sign-in, and isolated expiry/ledger calculations; owner controls and real billing remain absent. See [plan and owner previews](docs/PLANS_OWNER_PREVIEWS.md). Phases 91–95 add a local digest comparison, fake cleanup tests and unexecuted performance/OEM and security checklists; no OTA installer, signed release or device profiling exists. See [release audit](docs/RELEASE_READINESS_AUDIT.md) and [performance/OEM plan](docs/PERFORMANCE_OEM_TEST_PLAN.md). Phases 96–100 add synthetic Android tests, draft legal and operational checklists, and backend CI configuration; no official Android build, signed release, deployment or launch rehearsal has occurred. See [test/release status](docs/TEST_AND_RELEASE_STATUS.md) and [launch checklist](docs/LAUNCH_CHECKLIST.md). Stop requests are cooperative; real automation cancellation and actual screenshot/action safety are not implemented. Optional sensitive features and actual screen capture remain incomplete. Verification, resend, transfer, reset and owner email 2FA require a transaction-capable MongoDB replica set or sharded cluster; the existing standalone Compose database returns 503. **Live MongoDB, transaction/failover behavior, seed execution and real Brevo delivery have not yet been verified.** Active-session enforcement is not automatic for future routes; broader recovery, billing, quotas, Android/device-verified sign-in, assistant features, wake-word model, owner panel and trustworthy app attestation are not implemented. Mail is volatile, and a lost verification response can strand a session. Do not use for real accounts, payments, or secrets. See [signup](docs/SIGNUP.md), [verification](docs/SIGNUP_VERIFICATION.md), [resend](docs/SIGNUP_RESEND.md), [login](docs/LOGIN.md), [transfer](docs/SESSION_TRANSFER.md), [active-session](docs/ACTIVE_SESSION.md), [logout](docs/LOGOUT.md), [password reset](docs/PASSWORD_RESET.md), [owner login](docs/OWNER_LOGIN.md), and [session cleanup and guards](docs/SESSION_CLEANUP_GUARDS.md) documentation.

Recent experimental additions include guarded current-owner logout, an approximately timed OTP display clear, and a bounded authenticated manual calculator endpoint with Android screen source. These have fake/backend or host checks, **not** live replica-set or Android device verification. See [owner logout](docs/SESSION_CLEANUP_GUARDS.md) and [calculator contract](docs/MATH_TOOL.md). The calculator is independent of the disabled agent and is not financial advice.


The Android source has not been built or tested on an emulator/device: this environment lacks Android SDK/NDK and emulator tooling (an isolated JDK was used for host-only Kotlin checks). Release networking also needs a real verified host and pins. See [Android foundation](docs/ANDROID_FOUNDATION.md), [network security](docs/ANDROID_NETWORK_SECURITY.md), [integrity signals](docs/INTEGRITY_SIGNALS.md) and [backend integrity limits](docs/INTEGRITY_BACKEND.md), and [Android auth and permissions](docs/ANDROID_AUTH_PERMISSIONS.md), and [sensitive-permission limits](docs/ANDROID_SENSITIVE_PERMISSIONS.md), and [edge/avatar preview](docs/ANDROID_EDGE_AVATAR.md), and [overlay/stop limitations](docs/ANDROID_OVERLAY_SAFETY.md). Docker is unavailable in the current environment, so the Compose and API image build/startup remain unverified. See [phase.md](phase.md) and [panding.md](panding.md) for progress and blockers.

## Layout

- `backend-api/` — FastAPI foundation and MongoDB integration.
- `android-app/` — experimental Kotlin/Compose shell and security scaffolds, package `com.firangi.agent`.
- `owner-admin-web/` — planned optional static owner panel.
- `docs/` — architecture and implementation documentation.
- `.github/workflows/` — backend/source CI configured but not yet run on GitHub; Android signing/release remains a scaffold.

MongoDB is the database; Brevo SMTP is the transactional email provider. No third-party account is configured by this scaffold. Brevo setup, queue limitations, and template inputs are documented in [docs/BREVO_SMTP_TEMPLATES.md](docs/BREVO_SMTP_TEMPLATES.md).

## Local development

1. Start a local MongoDB server on port `27017`, or configure `MONGO_URI` for a reachable test deployment. The root Compose file can start **only** a local development MongoDB instance with `docker compose up -d`; stop it with `docker compose down`. It listens on localhost, has no authentication, and must not be exposed to the network or used for production. Docker Compose has not yet been tested here.
2. Optionally copy `.env.example` to `.env` in the repository root. Never commit real secrets. Environment variables override `.env` values. The API requires MongoDB at startup; it pings the server and creates indexes, and will fail to start if these operations fail.
3. Install and run the API from the repository root:

   ```sh
   python3 -m venv .venv
   .venv/bin/python -m pip install -r backend-api/requirements-dev.txt
   cd backend-api
   ../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
   ```

   Visit `http://127.0.0.1:8000/`; development API docs are at `/docs`. `GET /health` requires seeded app settings and reports maintenance and published minimum APK version; see [docs/HEALTH_AND_LOGGING.md](docs/HEALTH_AND_LOGGING.md).

The API Dockerfile uses `backend-api/` as its build context: `docker build -t firangi-api ./backend-api`. The container listens on `$PORT` (default `8000`) and must receive configuration through environment variables; no `.env` file is copied into the image. The default `127.0.0.1` MongoDB address refers to the container itself, so a container needs an appropriate reachable MongoDB URI and network configuration. Docker build and runtime have not yet been tested in this environment.

### Configuration

`.env.example` lists `APP_ENV`, `APP_NAME`, `MONGO_URI`, Brevo SMTP settings, `GEMINI_API_KEYS` (comma-separated), `APP_SIGNING_SECRET`, `EXPECTED_PKG_NAME`, `EXPECTED_CERT_SHA256`, and owner/bootstrap settings. Set `APP_ENV=production` to require explicit MongoDB configuration and the listed secrets, sender/owner emails, and certificate hash; the signing secret must be at least 32 characters. Validation is only a configuration safeguard: **production functionality and security are not complete**. Production disables interactive API documentation.

The owner/settings/release/plan bootstrap is an explicit command, not automatic application startup. Read [docs/SEED_SETUP.md](docs/SEED_SETUP.md) before using `python -m app.db.seed` and [docs/PLAN_LIMITS.md](docs/PLAN_LIMITS.md) for inactive plan defaults and cost assumptions. The initial password must be supplied securely and must not be committed or shared.

## Tests

From the repository root:

```sh
python3 -m unittest discover -s tests -v
PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests
```

The MongoDB, signup, seed, and rate-limiter unit tests use fakes; optional live tests are skipped unless `MONGO_TEST_URI` is set. The transaction test separately requires `MONGO_REPLICA_TEST_URI` pointing to an isolated replica set. Use an isolated test deployment only; details and index behavior are in [docs/MONGODB_COLLECTIONS.md](docs/MONGODB_COLLECTIONS.md). See [docs/DATA_MODELS.md](docs/DATA_MODELS.md), [docs/SECURITY_PRIMITIVES.md](docs/SECURITY_PRIMITIVES.md), and [docs/RATE_LIMITING.md](docs/RATE_LIMITING.md) for usage and limitations. Other placeholder test modules do not contain functional tests.
