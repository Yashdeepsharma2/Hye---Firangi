# Firangi — Pending Work & Progress

Pura 100-phase roadmap: [phase.md](phase.md).

## Current status

| Item | Status | Details |
|---|---|---|
| Phase 01: repository scaffold | ⏳ Scaffold complete; Docker verification pending | Requested structure aur scaffold checks pass hain. Docker Compose aur MongoDB startup abhi test nahi hue. |
| Phase 02: FastAPI foundation | ⏳ Implementation aur local tests complete; Docker image verification pending | Basic API, environment validation aur Dockerfile ban gaye; image build/run Docker ki non-availability ki wajah se pending hai. |
| Phase 03: MongoDB | ⏳ Implementation aur mocked tests complete; live database test pending | Motor lifecycle, retries aur indexes code mein hain; live MongoDB server available nahi tha. |
| Phase 04: security primitives | ⏳ Implementation aur unit tests complete; live nonce integration pending | Password, token, verification digest aur nonce helpers add hue; real MongoDB race test pending hai. |
| Phase 05: Brevo SMTP | ⏳ Implementation aur mocked tests complete; real delivery pending | STARTTLS mailer, templates aur in-memory queue add hue; real Brevo/inbox test pending hai. |
| Phase 06: initial seed | ⏳ Implementation aur mocked tests complete; live MongoDB seed pending | Explicit owner/settings/unpublished-release seed add hua; live database test pending hai. |
| Phase 07: plan seed | ⏳ Implementation aur mocked tests complete; live MongoDB seed pending | ₹20/₹40/₹60 aur owner ke inactive plan defaults add hue; quotas abhi enforce nahi hote. |
| Phase 08: data models | ⏳ Implementation aur unit tests complete; live MongoDB verification pending | Pydantic storage models, validation aur BSON/seeded-record checks add hue; live roundtrip pending hai. |
| Phase 09: rate limiting | ⏳ Implementation aur mocked tests complete; live MongoDB aur route integration pending | MongoDB sliding-window limiter signup par integrated; other endpoints aur live test pending. |
| Phase 10: errors, logging & health | ⏳ Implementation aur mocked tests complete; live MongoDB verification pending | Structured errors, safe app logger aur `/health` add hue; live database aur deployment log audit pending hain. |
| Phase 11: signup | ⏳ Implementation aur mocked tests complete; live MongoDB/Brevo aur recovery pending | Unverified signup aur volatile OTP queue integrated; delivery aur recovery pending hain. |
| Phase 12: signup verification | ⏳ Implementation aur mocked tests complete; live replica-set/Brevo verification pending | Transactional OTP verification aur first session code mein hain; broader route integration/recovery pending. |
| Phase 13: signup OTP resend | ⏳ Implementation aur mocked tests complete; live replica-set/Brevo verification pending | 60-second cooldown, shared hourly cap aur generation-based invalidation; recovery/abuse controls pending. |
| Phase 14: login lock | ⏳ Implementation aur mocked tests complete; live MongoDB verification pending | Password login, atomic session issuance aur 409 conflict metadata; live guard/recovery pending. |
| Phase 15: session transfer | ⏳ Implementation aur mocked tests complete; live replica-set/Brevo aur guard verification pending | Password + session-bound OTP se database session replace; Phase 16 guard ka mocked old-token rejection pass. |
| Phase 16: active-session dependency | ⏳ Implementation aur mocked tests complete; live replica-set verification pending | `/auth/session` aur `/auth/logout` guarded; future protected routes ko dependency explicitly lagani hogi. |
| Phase 17: current-session logout | ⏳ Implementation aur mocked tests complete; live replica-set verification pending | Atomic session clear/version increment aur stale-logout protection; live race/failover tests pending. |
| Phase 18: password reset | ⏳ Implementation aur mocked tests complete; live replica-set/Brevo verification pending | OTP reset transaction password update aur session revoke karta hai; live races/delivery pending. |
| Phase 19: owner login | ⏳ Implementation aur mocked tests complete; live MongoDB/Brevo aur authorization pending | MongoDB credentials, owner token aur optional OTP; Phase 20 owner session guard add hua, live verification pending. |
| Phase 20: session cleanup and owner guard | ⏳ Implementation aur mocked tests complete; live MongoDB verification pending | Idle expiry, bounded cleanup aur owner-only session route; future protected routes aur live races pending. |
| Phase 21: Android scaffold | ⏳ Source complete; build/device pending | Compose/Hilt, Gradle Kotlin DSL, SDK 26–35 aur dev/prod variants; JDK/SDK unavailable. |
| Phase 22: branding and release | ⏳ Source complete; release/device pending | English/Hindi, backup/cleartext rules, R8 aur shrink settings; merged APK unverified. |
| Phase 23: secure storage | ⏳ Source/tests added; device pending | Keystore-backed encrypted preferences; real device/invalidation/auth integration pending. |
| Phase 24: network security | ⏳ Source complete; real pins/TLS pending | HTTPS-only pinned client and rotation guide; no production endpoint/pins configured. |
| Phase 25: native scaffold | ⏳ Source and host C++ check complete; NDK/device pending | Public JNI configuration only; no integrity claims. |
| Phase 26: native signals | ⏳ Source/host checks; Android device pending | Signer comparison, tracing/marker heuristics; no attestation. |
| Phase 27: Android integrity guard | ⏳ Source complete; build/device pending | Package/signer/debugger/DEX checks; real release metadata pending. |
| Phase 28: backend integrity check | ⏳ Mocked tests complete; live/attestation pending | Single-use session-bound nonce aur untrusted release metadata comparison; no privilege grant. |
| Phase 29: tamper response | ⏳ Mocked tests complete; live delivery/privacy pending | Pseudonymous rejection events aur best-effort throttled owner alert. |
| Phase 30: invalid APK screen | ⏳ Source complete; device/backend integration pending | Local lockout screen aur configured release URL; not tamper-proof. |
| Phase 31: app shell | ⏳ Experimental source; Android/end-to-end pending | Auth flows aur role-specific placeholder home. |
| Phase 32: session interceptor | ⏳ Source; Android/device security tests pending | Exact authenticated response codes par local session clear/lockout. |
| Phase 33: permission dashboard | ⏳ Source; device/OEM tests pending | Microphone/notifications/overlay live cards aur settings. |
| Phase 34: microphone/notifications | ⏳ Source; runtime permission tests pending | User-initiated rationale/request; no recording. |
| Phase 35: overlay | ⏳ Source; device/OEM tests pending | Guided settings aur on-resume refresh; later phases add a temporary preview service. |
| Phase 36: accessibility | ⏳ Setup-only source; device pending | No content retrieval or actions. |
| Phase 37: notification listener | ⏳ Experimental source; privacy/device pending | Explicit short-lived package-scoped OTP task; no auto-submit. |
| Phase 38: screen capture | ⏳ Partial source; actual capture/device pending | Consent/projection lifecycle scaffold; no frames collected. |
| Phase 39: foreground service/OEM | ⏳ Source/guidance; device and policy pending | Projection notification pause/stop, optional battery settings. |
| Phase 40: optional permissions | ⏳ Partial; future features pending | In-memory revocation warning; no contacts/calls/camera/media/calendar/SMS features. |
| Phase 41: overlay service | ⏳ Preview source; Android/device pending | Short-lived WindowManager/Compose service; edge preview added in Phase 42. |
| Phase 42: edge handle | ⏳ Preview source; real wake/device pending | Drag/snap aur tap-to-preview; no audio activation. |
| Phase 43: edge tuck | ⏳ Source; device/gesture tests pending | Idle dim/tuck aur orientation-specific placement. |
| Phase 44: glow border | ⏳ Preview only; voice/touch/device pending | Four non-touchable windows respond to demo states; passthrough not guaranteed. |
| Phase 45: avatar states | ⏳ Preview only; real state/device pending | Eight demo states, no assistant actions. |
| Phase 46: status pill | ⏳ Preview source; live state/device pending | English/Hindi/Hinglish demo labels. |
| Phase 47: quick chat | ⏳ Preview only; real chat/voice pending | Placeholders, open app and stop; no transcript/reply source. |
| Phase 48: capture safety | ⏳ Partial; screenshot/action/device pending | Projection overlay blocker; touch and screenshot safety unverified. |
| Phase 49: feedback | ⏳ Preview source; device/live integration pending | Muted-by-default demo sounds and haptics. |
| Phase 50: emergency stop | ⏳ Partial; real speech/automation pending | Floating/local stop, cooperative hook, foreground-only optional volume shortcut. |
| Phase 51: mic service | ⏳ Experimental self-test only | Explicit local 10-second foreground test; continuous wake listener pending. |
| Phase 52: wake model | ⏳ Research only | No Hey Firangi model selected, trained or integrated. |
| Phase 53: wake settings | ⏳ Partial source | Inactive saved preferences and user-confirmed mic test; device verification pending. |
| Phase 54: audio interruptions | ⏳ Partial source | Best-effort stop on some conflicts; no auto-resume or complete conflict detection. |
| Phase 55: VAD | ⏳ Energy heuristic only | Not speech detection or actual command endpointing. |
| Phase 56: recognition | ⏳ Experimental source | Explicit Android on-device one-shot preview; no voice commands or verified provider privacy. |
| Phase 57: text-to-speech | ⏳ Experimental fixed sample | Hindi/English sample and speed/pitch controls; no general formatter. |
| Phase 58: barge-in | ⏳ Manual stop only | Stop hooks for previews; no spoken interruption or auto-reopen. |
| Phase 59: wake bridge | ⏳ Pending | Avatar remains a disconnected manual preview; no wake trigger. |
| Phase 60: local commands | ⏳ Partial typed actions | Exact phrases and explicit confirmation; device/system behavior unverified. |
| Phase 61: Gemini gateway | ⏳ Disconnected experimental source | SDK and explicit model routing; no live provider verification. |
| Phase 62: API key pool | ⏳ Process-local only | Bounded leases/cooldown; no distributed coordination or durable quota. |
| Phase 63: prompts | ⏳ Partial source | Language/identity and separated user data; no guaranteed grounding or injection defense. |
| Phase 64: action schema | ⏳ Proposals only | Strict typed validation; no executor, authorization or safety guarantee. |
| Phase 65: agent endpoints | ⏳ Fail-closed placeholders | Active session and rate limit then 503; integrity attestation/quota absent. |
| Phase 66–100 | Pending | Implementation aur phase-specific tests abhi shuru nahi hue. |

**Important:** Signup initiation, experimental verification/first session, password login, OTP session transfer, current-session logout, experimental OTP password reset aur owner login implemented hain, lekin live MongoDB replica-set/nonce/seed/limiter/health aur real Brevo delivery verification pending hai. Standalone Compose verification/resend/transfer/reset/owner 2FA transactions support nahi karta. Active-session dependency `/auth/session` aur `/auth/logout` par integrated hai; future protected routes, owner logout, lost-response recovery, billing aur agent routes fail-closed 503 hain; seeded flags aur quotas enforce nahi hote. Android mein experimental shell/security scaffolds hain; owner panel aur release pipeline largely placeholders hain. Real accounts/payments/secrets ke liye use na karein.

## Phase 01 — Task checklist

- [x] ✅ Requested Phase 01 directory layout aur named scaffold files banana; empty asset/UI directories ke liye `.gitkeep` rakha hai.
- [x] ✅ Firangi branding, package path `com.firangi.agent` aur planned wake phrase document karna.
- [x] ✅ README, `.env.example`, `.gitignore` aur local MongoDB-only Compose scaffold banana.
- [x] ✅ Requested folder/file layout ke automated checks add aur run karna.
- [x] ✅ Python placeholders, Android XML aur owner panel JSON syntax check karna.
- [x] ✅ Local secrets aur signing-key ignore rules check karna; example environment mein secret values blank verify karna.
- [x] ✅ Application scaffold mein prohibited provider integration aur hardware-identifier names ka check run karna.
- [ ] ⏳ Docker available environment mein `docker compose config` aur `docker compose up -d` ke baad MongoDB startup verify karna. Docker is environment mein installed nahi hai.
- [ ] ⏳ Docker verification pass hone ke baad Phase 01 ka final acceptance mark karna. User ke request par Phase 02 ka local implementation shuru kiya gaya; Phase 01 ka blocker abhi bhi open hai.

### Verification results

- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**; includes paths, branding, example secrets, Git ignore rules, source syntax aur forbidden-integration checks.
- ⏳ `docker compose config` aur local MongoDB startup — **not run**; Docker unavailable.
- These checks scaffold ko validate karte hain; backend, Android app, SMTP ya billing functionality verify nahi karte.

## Phase 02 — Task checklist

- [x] ✅ FastAPI app aur basic `/` foundation endpoint implement kiya; local development docs enable hain.
- [x] ✅ `APP_ENV`, app name, MongoDB URI, Brevo, Gemini, signing secret, expected package/certificate aur owner email environment configuration add ki.
- [x] ✅ Development defaults, masked secret values, production required-settings validation aur basic configuration checks implement kiye.
- [x] ✅ Runtime/dev dependencies, lightweight non-root Dockerfile aur `.dockerignore` add kiya.
- [x] ✅ Local API startup aur endpoint smoke test pass; foundation tests aur Phase 01 regression checks pass.
- [ ] ⏳ Docker image build aur container startup test — Docker is environment mein installed nahi hai.
- [ ] ⏳ Docker verification ke baad Phase 02 ka final acceptance mark karna. MongoDB aur Brevo code add hua hai, lekin live service verification pending hai.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_foundation.py` — **11 passed** (one dependency deprecation warning).
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ Local Uvicorn start karke `/` aur `/docs` par HTTP 200 check kiya; server cleanly stop hua.
- ⏳ `docker build -t firangi-api ./backend-api` aur container startup — **not run**; Docker unavailable.

## Phase 03 — Task checklist

- [x] ✅ Motor async client, bounded startup retry, timeouts aur clean shutdown implement kiya; post-startup pool reconnection driver handle karta hai.
- [x] ✅ Users, owner, plans, orders, activation codes, OTP, usage, tamper aur releases ke requested indexes implement kiye, including OTP TTL.
- [x] ✅ Future write/lookup paths ke liye email normalization helper aur TTL limitations document ki; routes mein enforcement later phases mein hoga.
- [x] ✅ FastAPI lifecycle aur startup failure behavior, index definitions, retries, redacted failures aur cleanup ko mocked tests se check kiya.
- [x] ✅ Opt-in live integration test add kiya jo isolated random test database use karta hai.
- [ ] ⏳ Live MongoDB par actual startup, indexes, unique constraint aur integration test verify karna. `MONGO_TEST_URI` aur MongoDB server yahan available nahi hain.
- [ ] ⏳ Docker environment mein Phase 01/02 checks ke saath MongoDB integration verify karne ke baad Phase 03 ka final acceptance mark karna.
- [ ] ⏳ Motor ke upstream deprecation ke kaaran production se pehle PyMongo async driver migration evaluate karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **19 passed, 1 skipped**; live MongoDB test skip hua. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ Actual Motor driver ke saath unavailable localhost port par fail-closed startup aur cleanup check pass hua; yeh live MongoDB integration test nahi hai.
- ⏳ `MONGO_TEST_URI=... PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_mongo.py` — isolated live database required; not run. Credentials chat ya repository mein share na karein.

## Phase 04 — Task checklist

- [x] ✅ Argon2id password hashing, verification aur rehash check implement kiya.
- [x] ✅ Six-digit random OTP aur subject/purpose-bound keyed verification digests, constant-time comparison ke saath add kiye.
- [x] ✅ Random UUID v4 session IDs aur required claims, issuer, audience, algorithm aur expiry validation wale signed access tokens add kiye.
- [x] ✅ Random MongoDB nonce generation, hashed storage, expiry predicate, atomic single-use consume aur TTL index add kiya.
- [x] ✅ Password, token tampering/expiry/claims, OTP aur mocked concurrent nonce tests pass; security limitations document ki.
- [ ] ⏳ Isolated live MongoDB par nonce TTL index aur concurrent single-use integration test verify karna; server yahan available nahi hai.
- [ ] ⏳ Phase 04 ka final acceptance live nonce/security tests ke baad mark karna; auth routes, active-session guard aur rate limits ka mocked integration add hua hai.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **37 passed, 1 skipped**; live MongoDB integration test skip hua. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ⏳ Live MongoDB nonce TTL aur race test — `MONGO_TEST_URI` ke saath isolated test server chahiye; not run.

## Phase 05 — Task checklist

- [x] ✅ Brevo-only `aiosmtplib` sender: port 587, required STARTTLS aur certificate validation; plaintext fallback nahi.
- [x] ✅ Seven Firangi-branded plain-text/HTML templates; HTML escaping, fixed subjects aur validated email addresses.
- [x] ✅ Bounded in-memory retry queue, expiry checks, queue capacity, temporary/permanent/uncertain results aur shutdown handling.
- [x] ✅ Queue application lifecycle se connect ki; incomplete SMTP configuration reject hoti hai. Koi route abhi email send nahi karta.
- [x] ✅ Mock SMTP, template, retry, expiry, queue aur lifecycle tests pass; setup aur queue limitations document ki.
- [ ] ⏳ Verified Brevo sender ke saath real SMTP connection aur controlled inbox delivery test. Credentials, sender/domain aur suitable outbound network yahan available nahi hain.
- [ ] ⏳ Real delivery test aur failure handling review ke baad Phase 05 ka final acceptance mark karna. OTP/billing integration future phases mein hai.
- [ ] ⏳ Production ke liye durable/secure delivery strategy, rate limits, monitoring aur bounce tracking evaluate karna: current queue process restart par lost hoti hai.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **55 passed, 1 skipped**; live MongoDB test skip hua. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ Real Brevo SMTP aur inbox delivery — **not run**. SMTP acceptance ko inbox delivery nahi maana jayega.

## Phase 06 — Task checklist

- [x] ✅ Explicit seed command banaya; API startup par automatically owner create nahi hota.
- [x] ✅ Owner email normalize karke initial password Argon2id hash mein store hota hai; alert email aur owner/unlimited-quota flags add kiye.
- [x] ✅ Firangi app settings, configurable model aur optional UPI fields ke saath unpublished initial release placeholder seed kiya.
- [x] ✅ Insert-only upserts, existing owner/settings preservation, identity conflicts aur interrupted seed ke baad safe rerun cover kiya.
- [x] ✅ Seed configuration, secure usage aur limitations document ki; unit tests pass hue.
- [ ] ⏳ Isolated live MongoDB par owner/settings/release seed aur idempotency test run karna; server yahan available nahi hai.
- [ ] ⏳ Real database verification ke baad Phase 06 final acceptance mark karna. Owner authorization, quota enforcement aur actual APK release pending hain; inactive commercial plan defaults Phase 07 mein add hue.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **72 passed, 2 skipped**; live MongoDB index/nonce aur seed tests skip hue. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ `MONGO_TEST_URI` ke saath isolated live seed test — **not run**. Credentials chat ya repository mein share na karein.

## Phase 07 — Task checklist

- [x] ✅ ₹20 Starter, ₹40 Pro, ₹60 Ultra aur ₹0 owner-only inactive plan defaults add kiye.
- [x] ✅ Paid plans ke liye monthly task, Flash-Lite input/output (thinking included), zero Pro-token, camera/PDF aur per-task step caps define kiye.
- [x] ✅ Owner plan non-public/owner-only aur planned unlimited metadata; unsafe existing owner plan par seed fail hota hai.
- [x] ✅ Insert-only upserts se existing prices/quotas preserve; missing-plan recovery aur idempotency mocked tests se verify ki.
- [x] ✅ Cost assumptions, unenforced quota aur unlimited owner ke risks [PLAN_LIMITS.md](docs/PLAN_LIMITS.md) mein document kiye.
- [ ] ⏳ Isolated live MongoDB par plan seed, price preservation aur idempotency test run karna; server yahan available nahi hai.
- [ ] ⏳ Billing, quota enforcement aur owner authorization implement/test karke hi plans activate karna. Current records inactive hain; koi zero-loss guarantee nahi hai.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **77 passed, 2 skipped**; live MongoDB tests skip hue. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ Isolated live MongoDB plan-seed test — **not run**; `MONGO_TEST_URI` aur test server required.

## Phase 08 — Task checklist

- [x] ✅ User, owner, plan, order, OTP, activation code, usage log, tamper event aur app release ke Pydantic storage models add kiye.
- [x] ✅ Unknown fields reject hote hain; hardware identifier fields nahi hain. Email normalization aur UTC-aware date validation shared hai.
- [x] ✅ Password/OTP/code hashes aur active-session ID ordinary dumps/repr se exclude; database storage ke liye explicit revalidated `to_mongo()` add kiya.
- [x] ✅ Seeded owner, plan aur draft-release records, BSON serialization, invalid data, plan restrictions aur nested changes ke tests pass.
- [x] ✅ MongoDB client mein timezone-aware BSON date decoding add ki; model limitations document ki.
- [ ] ⏳ Isolated live MongoDB par seeded-record/model roundtrip test run karna; server yahan available nahi hai.
- [ ] ⏳ Future routes/repositories mein request DTOs, authorization aur model validation enforce karna; direct MongoDB writes Pydantic checks bypass kar sakte hain.
- [ ] ⏳ Database schema/migration review aur live verification ke baad Phase 08 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **100 passed, 2 skipped**; live MongoDB tests skip hue. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ Live MongoDB model roundtrip — **not run**; isolated test server aur `MONGO_TEST_URI` required.

## Phase 09 — Task checklist

- [x] ✅ MongoDB-based rolling-window per-IP aur per-email rate-limit helper aur provisional login/OTP/redemption/agent policies add ki.
- [x] ✅ Atomic per-bucket updates, server-time window, TTL index, keyed identity hashes aur bounded event storage implement ki.
- [x] ✅ 429/Retry-After aur fail-closed 503 guard helper; trusted forwarded headers bina configuration ke accept nahi hote.
- [x] ✅ Mocked concurrent attempts, expiry, failure, timeout aur test-route HTTP checks pass hue.
- [ ] ⏳ Isolated live MongoDB par aggregation pipeline, TTL index aur concurrent rate limiting verify karna.
- [x] ✅ Signup initiation par OTP-send guard integrate kiya; valid request par hashing/writes se pehle check hota hai.
- [x] ✅ Password login par rate guard integrate hua; credential verification se pehle check hota hai.
- [x] ✅ Transfer request/confirmation par login aur OTP guards integrate hue.
- [ ] ⏳ Code redemption aur agent routes banne par guard integrate karna; invalid-body aur edge IP protection bhi pending.
- [x] ✅ Signup resend ke liye 60-second cooldown add hua; signup aur resend hourly `otp_send` bucket share karte hain.
- [ ] ⏳ Provider-wide SMTP/API budgets aur deployment-specific trusted-proxy handling implement/test karna; per-IP/email caps akela provider quota guarantee nahi karte.
- [ ] ⏳ Live verification aur route integration ke baad Phase 09 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **115 passed, 3 skipped**; live MongoDB tests skip hue. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ Real MongoDB rate-limiter pipeline/concurrency test — **not run**; isolated test server aur `MONGO_TEST_URI` required.

## Phase 10 — Task checklist

- [x] ✅ Structured JSON error responses, safe messages aur server-generated request IDs add kiye; valid Retry-After preserve hota hai.
- [x] ✅ Allowlist-based JSON application logger add kiya jo message text, exceptions aur arbitrary sensitive extras omit karta hai.
- [x] ✅ `/health` uptime, MongoDB maintenance status aur latest published release ka minimum APK version report karta hai; missing/invalid data par 503.
- [x] ✅ Mocked health, database failures, invalid requests, secret redaction aur partial-response failure tests pass; Docker/local Uvicorn command mein access logs disable kiye.
- [ ] ⏳ Isolated live MongoDB par health read test run karna aur Docker image/startup verify karna; yahan server/Docker available nahi hain.
- [ ] ⏳ Reverse proxy, cloud aur third-party logs ka privacy audit karna; safe application logger unhe control nahi karta.
- [ ] ⏳ Maintenance enforcement aur future auth/billing-specific error codes implement karna; health endpoint sirf status report karta hai.
- [ ] ⏳ Live verification aur deployment log audit ke baad Phase 10 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **128 passed, 4 skipped**; live MongoDB tests skip hue. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ Live MongoDB health integration aur Docker verification — **not run**; isolated MongoDB server aur Docker required.

## Phase 11 — Task checklist

- [x] ✅ Name, age, mobile, email, password aur language preference validate karke unverified account aur Argon2id hash create kiya.
- [x] ✅ Six-digit OTP ka purpose/email-bound keyed digest aur ten-minute expiry store; user id binding aur Brevo volatile queue integration.
- [x] ✅ Signup par rate limiting, bounded hashing, unique-email duplicate handling, partial TTL aur best-effort compensation; mocked failure/concurrency tests pass.
- [ ] ⏳ Isolated live MongoDB par unique/index/TTL behavior aur concurrent signup verify karna; real Brevo SMTP/inbox delivery test karna.
- [ ] ⏳ Mail loss, process crash aur partial/uncertain writes ki durable recovery aur operational monitoring design karna; 202 delivery guarantee nahi hai.
- [ ] ⏳ Unverified accounts ki broader recovery, enumeration/timing aur distributed abuse hardening, provider-wide budget aur edge request controls implement/test karna.
- [x] ✅ Phase 12 mein OTP expiry, attempt limit, single use aur transactional verification/session creation code add hua; live validation pending.
- [x] ✅ Phase 13 mein signup-only resend aur generation handling add hui; live validation pending.
- [ ] ⏳ Session enforcement aur broader recovery ke bina auth usable nahi hai.
- [ ] ⏳ Live verification aur outstanding reliability/security work ke baad Phase 11 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **144 passed, 5 skipped**; live MongoDB tests skipped. Starlette deprecation aur Pydantic field metadata warnings hain.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live MongoDB, real Brevo delivery aur Docker — **not run**; isolated deployment, configured account aur Docker required.

## Phase 12 — Task checklist

- [x] ✅ Signup verification request, six-digit code validation, per-IP/email guard aur generic invalid-code response.
- [x] ✅ OTP expiry, user/purpose binding, single use aur per-code five-attempt limit; latest-code selection.
- [x] ✅ Snapshot/majority MongoDB transaction mein code consume, verified status, unverified TTL field unset aur one-hour initial session/token.
- [x] ✅ Best-effort Brevo welcome template/queue aur mocked concurrent attempts, rollback, locked/expired OTP, fail-closed aur HTTP tests.
- [ ] ⏳ Isolated MongoDB replica set par transaction concurrency, TTL races, rollback, unknown commit/failover aur uniqueness tests run karna; current standalone Compose supports nahi karta.
- [ ] ⏳ Real Brevo controlled inbox par signup/welcome delivery verify karna; queue volatile aur best effort hai.
- [ ] ⏳ Lost response/unknown commit ke liye safe session recovery, anti-abuse/provider-wide budget aur durable mail design karna.
- [x] ✅ Phase 14 mein password login aur issuance lock add hue; live verification pending.
- [x] ✅ Phase 15 mein OTP session transfer ka database transition add hua; live verification pending.
- [x] ✅ Phase 16 mein `/auth/session` par active-session/ban guard add hua; live verification pending.
- [x] ✅ Phase 17 mein guarded current-session logout add hua; live verification pending.
- [ ] ⏳ Future protected routes par guard aur live security tests pending; real users ke liye use na karein.
- [ ] ⏳ Live verification aur outstanding security/recovery review ke baad Phase 12 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **168 passed, 6 skipped**; live MongoDB tests skip hue; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur real Brevo inbox tests — **not run**; `MONGO_REPLICA_TEST_URI` isolated replica set aur configured Brevo required.

## Phase 13 — Task checklist

- [x] ✅ Signup OTP resend endpoint, shared 3/hour per-email and 20/hour per-IP `otp_send` request cap aur 60-second server-time cooldown.
- [x] ✅ MongoDB transaction mein user OTP generation increment aur naya 10-minute digest; verification current generation hi accept karta hai, including legacy generation-zero records.
- [x] ✅ Still-unexpired OTP values ka collision check, generic eligibility response aur best-effort volatile Brevo queue.
- [x] ✅ Mocked cooldown, concurrent resend/verify, rollback, TTL deletion, collision, unknown commit, queue failure aur HTTP guard tests.
- [ ] ⏳ Isolated live MongoDB replica-set par transaction/write-conflict/TTL/failover tests aur real Brevo controlled-inbox delivery test; standalone Compose supported nahi.
- [ ] ⏳ Durable delivery aur unknown-commit recovery, coordinated generation-aware deployment, provider-wide budgets aur quota-exhaustion/abuse protection.
- [ ] ⏳ Expired-account/session recovery, durable reset delivery aur future protected routes par active-session integration pending hain.
- [ ] ⏳ Live verification aur outstanding reliability/security review ke baad Phase 13 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **188 passed, 7 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur real Brevo inbox tests — **not run**; `MONGO_REPLICA_TEST_URI` isolated replica set aur configured Brevo required.

## Phase 14 — Task checklist

- [x] ✅ Email/password login, generic 401 responses, fail-closed rate limiter aur bounded Argon2 verification; missing accounts par dummy verification.
- [x] ✅ MongoDB atomic conditional session acquisition; valid active session par 409 `SESSION_ALREADY_ACTIVE`, UTC-hour-masked start time aur fixed-choice friendly phone label.
- [x] ✅ Signup verification ke initial session mein optional friendly label aur server-side start time; no hardware identifiers.
- [x] ✅ Mocked concurrent login, password-change race, expiration, invalid session state, error redaction, lost-write uncertainty aur HTTP guard tests.
- [ ] ⏳ Isolated live MongoDB par concurrent login, server-time predicates aur failover test; real signup-to-login/Brevo aur deployment proxy verification bhi pending.
- [x] ✅ Phase 15 mein OTP session transfer ka database transition add hua; live verification pending.
- [x] ✅ Phase 16 mein `/auth/session` par active-session/ban/version guard add hua; live verification pending.
- [x] ✅ Phase 17 mein guarded current-session logout add hua; live verification pending.
- [ ] ⏳ Future protected routes, lost-response recovery aur expiry cleanup implement/test karna. Real accounts ke liye tokens use na karein.
- [ ] ⏳ Login abuse controls, password rehash-on-login, operational recovery aur real deployment security review pending.
- [ ] ⏳ Live verification aur outstanding security/recovery review ke baad Phase 14 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **215 passed, 8 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live MongoDB/failover, replica-set signup aur real Brevo inbox tests — **not run**; isolated MongoDB aur configured Brevo required.

## Phase 15 — Task checklist

- [x] ✅ Password-authenticated transfer request aur confirmation, shared login/OTP guards, 60-second cooldown aur generic errors.
- [x] ✅ User/current session/version/generation-bound hashed OTP; expiry, single-use aur five-attempt checks; transaction mein database session replacement/version increment.
- [x] ✅ Brevo OTP queue aur successful transfer ke baad best-effort security alert; mocked concurrency, stale code, rollback, cancellation, password aur delivery failure tests.
- [ ] ⏳ Isolated live MongoDB replica-set concurrency/failover/TTL tests aur real Brevo OTP/alert inbox delivery verify karna; standalone Compose supported nahi.
- [x] ✅ Phase 16 ka dependency `/auth/session` par current session ID/version, expiry aur ban checks karta hai; mocked transfer mein old token reject hua. Signature-only validation ab bhi purane token ko accept kar sakti hai.
- [ ] ⏳ Har future protected route par dependency integrate karna aur live replica-set par old-token rejection verify karna.
- [ ] ⏳ Durable mail, idempotent unknown-commit recovery, provider-wide abuse controls aur session transfer deployment review pending.
- [ ] ⏳ Live verification aur old-token rejection enforcement ke baad Phase 15 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **242 passed, 9 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur real Brevo OTP/alert delivery — **not run**; Phase 16 old-token rejection mocked tests mein pass, live test pending.

## Phase 16 — Task checklist

- [x] ✅ User bearer-token dependency, JWT validation aur current MongoDB user/session, version, expiry aur ban checks; mismatch par 401 `SESSION_REVOKED`.
- [x] ✅ `/auth/session` aur `/auth/logout` par guard integrated; mocked transfer/logout ke baad old token reject hota hai; signature-only validation ka limitation documented.
- [x] ✅ Primary linearizable read, unique-email index hint, bounded timeout aur 503 fail-closed behavior; sensitive fields response/logs se excluded.
- [x] ✅ Mocked invalid/duplicate headers, invalid/expired tokens, bans, state mismatch, malformed documents, timeout, lifecycle aur transfer tests.
- [ ] ⏳ Isolated live MongoDB replica set par linearizable index/query, transfer/old-token rejection, concurrent updates aur failover verify karna; yahan server available nahi hai.
- [ ] ⏳ Har future user-protected route par dependency explicitly integrate karna; sensitive writes mein session/version/state atomic predicates aur long-lived stream rechecks design karna.
- [ ] ⏳ Pre-auth IP/edge limits, trusted proxy, operational capacity aur owner-specific authorization implement/test karna; guard global middleware nahi hai.
- [ ] ⏳ Live verification aur future route integration ke baad Phase 16 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **265 passed, 10 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/linearizable/failover test — **not run**; `MONGO_REPLICA_TEST_URI` isolated transaction-capable replica set required.

## Phase 17 — Task checklist

- [x] ✅ Guarded `POST /auth/logout` current user session ID, expiry aur metadata clear karke version atomically increment karta hai; acknowledged success par 204.
- [x] ✅ Session ID/version, verified/ban flags, scalar types aur token/session expiry ke conditional predicates stale logout ko naya session clear karne se rokte hain.
- [x] ✅ Mocked logout/transfer races, pending transfer OTP invalidation, old-token rejection aur naya login/version tests.
- [x] ✅ Majority-write requirement, failure/timeout/cancellation/unknown-outcome, replay aur sanitized HTTP error tests.
- [ ] ⏳ Isolated live MongoDB replica-set par real compare-and-set, linearizable old-token rejection, transfer/logout race aur failover verify karna; yahan server available nahi hai.
- [ ] ⏳ Har future protected route par guard aur sensitive writes par atomic state predicates integrate karna; in-flight requests ko automatic cancellation nahi milti.
- [ ] ⏳ Pre-auth edge limits, session recovery, owner logout aur deployment privacy/security audit pending.
- [ ] ⏳ Live verification aur security/recovery review ke baad Phase 17 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **293 passed, 11 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/logout-transfer race aur failover test — **not run**; `MONGO_REPLICA_TEST_URI` isolated transaction-capable replica set required.

## Phase 18 — Task checklist

- [x] ✅ Password reset request/confirm routes, generic request response, shared rate limits aur Brevo OTP template integrated.
- [x] ✅ Generation/cooldown, keyed OTP digest, expiry, attempt limit aur transactional single-use confirmation.
- [x] ✅ Password hash update, active session clear aur version increment transaction mein; old guard token, stale transfer aur login snapshot mocked tests.
- [x] ✅ Queue failure, unknown outcome, rollback, replay aur validation tests; bounded password hashing.
- [ ] ⏳ Isolated live replica-set, concurrent reset/login/transfer, failover aur actual Brevo delivery verify karna.
- [ ] ⏳ Enumeration/timing, provider abuse, shared limiter, durable delivery/recovery aur production security review pending.
- [ ] ⏳ Live verification aur review ke baad final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **300 passed, 12 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur Brevo inbox delivery — **not run**; isolated services required.

## Phase 19 — Task checklist

- [x] ✅ Seeded MongoDB owner credentials, bounded password verification aur owner-scoped 15-minute token.
- [x] ✅ Optional seeded email 2FA with generation, credential/session binding, expiry, attempt limit, transactional consume aur shared rate limits.
- [x] ✅ Mocked replay, race, rollback, queue failure, unknown commit, legacy password-only aur user-role separation tests.
- [x] ✅ Phase 20 owner authorization dependency aur session cleanup add karta hai; signed token alone authorization nahi hai.
- [ ] ⏳ Owner logout aur live authorization/revocation verification pending.
- [ ] ⏳ Isolated live MongoDB replica-set concurrency/failover, actual Brevo inbox delivery aur security/recovery review pending.
- [ ] ⏳ Existing owner ke 2FA/credential changes ka reviewed procedure aur durable mail/recovery implement karna.
- [ ] ⏳ Live verification aur review ke baad final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **321 passed, 13 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur Brevo inbox delivery — **not run**; isolated services required.

## Phase 20 — Task checklist

- [x] ✅ User 30-minute aur owner 10-minute idle timeout; absolute token expiry unchanged.
- [x] ✅ Fresh user/owner checks aur server-time majority-write activity touch; stale/idle sessions cannot be revived in mocked tests.
- [x] ✅ Owner-only protected router aur `/owner/session`; role separation, invalid/revoked credentials aur failure tests.
- [x] ✅ Bounded best-effort session cleanup, version increment, replacement safety aur startup/shutdown lifecycle.
- [x] ✅ Legacy sessions without activity timestamp fail closed; reauthentication aur rollout caveats documented.
- [ ] ⏳ Live replica-set, failover, simultaneous cleanup/touch/login, sharding/index aur load verification pending.
- [ ] ⏳ Future owner/business routes ko guarded router, route-specific authorization aur atomic write checks dena; owner logout pending.
- [ ] ⏳ Production monitoring, edge throttling, secure recovery aur final security review ke baad acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **335 passed, 14 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover/concurrency aur Brevo delivery — **not run**; isolated services required.

## Phases 21–25 — Android foundation checklist

- [x] ✅ Phase 21 Kotlin/Compose/Material 3/Hilt shell, Gradle wrapper, minSdk 26/targetSdk 35 aur dev/prod flavors (release build type alag).
- [x] ✅ Phase 22 English/Hindi launcher strings, backup/transfer exclusions, cleartext disabled aur release R8/resource shrinking/log rules source mein.
- [x] ✅ Phase 23 Keystore-backed encrypted preferences, token/language/sensitivity APIs aur instrumentation tests source mein.
- [x] ✅ Phase 24 HTTPS-only single-origin client, two-pin fail-closed configuration aur rotation guide; koi fake production endpoint/pin nahi.
- [x] ✅ Phase 25 CMake/JNI public configuration scaffold; host C++ shim compilation/execution pass.
- [ ] ⏳ JDK 17, Android SDK/NDK/CMake, Google Maven aur emulator/device available karke actual Gradle debug/release build, Kotlin unit aur instrumented tests chalana.
- [ ] ⏳ Real backend HTTPS origin aur verified independent primary/backup SPKI pins configure karke live TLS negative/backup/rotation tests chalana.
- [ ] ⏳ Keystore invalidation, backup/restore/OEM, R8/JNI/ABI packaging, signing, security review aur final acceptance pending.
- [ ] ⏳ Android auth/session integration, wake model, native integrity/attestation, owner UI aur release pipeline later phases mein pending.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **11 passed**, including 4 Android host checks; native check uses host `g++` with a JNI shim, not the NDK.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **335 passed, 14 skipped**, dependency warnings hain; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ `cd android-app && ./gradlew --version` — **not successful**: Java/JDK absent. Android build, Gradle unit tests, instrumented tests, emulator/device, TLS and signing not run.

## Phases 26–30 — Integrity signals and response checklist

- [x] ✅ Native signer-digest, debugger aur limited instrumentation heuristics; C++ host JNI shim checks.
- [x] ✅ Android package/signer/debuggable/DEX source checks aur local blocked screen; debug build explicitly unverified.
- [x] ✅ Authenticated session-bound 90-second nonce aur published release metadata comparison; success is explicitly **unattested**, not authorization.
- [x] ✅ Rejected reports par pseudonymous fixed-reason events, 30-day TTL target aur throttled best-effort owner alert; check request returns 403.
- [x] ✅ Release metadata/DEX digest tooling, official URL restrictions aur security/privacy limitations document ki.
- [ ] ⏳ Android Kotlin/NDK/ABI/R8 build, real release signer/DEX/URL, screen/accessibility/OEM aur emulator/device tests pending.
- [ ] ⏳ Client-to-backend integrity reporting/session interception, independent attestation aur safe release publishing pipeline pending.
- [ ] ⏳ Live MongoDB indexes/TTL/nonce races/failover, real Brevo alert delivery, abuse/privacy review aur final acceptance pending.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped**; live database tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **13 passed**, including host JNI shim and APK digest checks; not Android/NDK/device tests.
- ✅ `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Android build/device, real TLS/release signing, MongoDB replica set aur Brevo delivery not run; required tools/services unavailable.

## Phases 31–35 — App shell and permissions checklist

- [x] ✅ Experimental Compose startup, user/owner login, signup/OTP/resend, reset, session transfer dialog aur role-aware placeholder home source.
- [x] ✅ Secure token/role storage, guarded restore aur tagged authenticated-response interceptor; revoked session clears local token; invalid app opens lockout.
- [x] ✅ Microphone/notification/overlay status dashboard, Hinglish rationales, explicit OS requests/settings aur on-resume refresh.
- [x] ✅ Source-level host checks aur JVM/instrumentation test sources; docs describe trust, lifecycle aur offline limitations.
- [ ] ⏳ Android Gradle compilation, JVM/instrumentation tests, device/OEM permission flows, Compose accessibility/lifecycle aur release verification pending.
- [ ] ⏳ Real HTTPS/pin/backend integration, OTP/Brevo delivery, replica-set behavior, security review aur invalid-app reporting integration pending.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **14 passed**; source/host checks only.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped**, dependency warnings; no live database.
- ⏳ Android JDK/SDK/NDK/emulator unavailable, so no Android build, tests or live permission verification.

## Phases 36–41 — Sensitive permissions and overlay checklist

- [x] ✅ Setup-only accessibility service, explicit settings guide; window content aur actions disabled.
- [x] ✅ Notification access disclosure aur explicit, bounded in-memory one-time package-gated OTP task; no history, auto-submit or network upload.
- [x] ✅ Projection consent/foreground-service source with pause/stop aur lifecycle callbacks; no image output surface or stored frames.
- [x] ✅ Optional battery-settings guide, dashboard revocation warning aur short-lived Compose overlay preview with teardown/rotation source.
- [x] ✅ Android test sources and host XML/source wiring checks; security and OEM limitations documented.
- [ ] ⏳ Actual screenshot/frame capture, assistant task integration, robust app identity verification aur comprehensive privacy/security review pending.
- [ ] ⏳ Contacts/calls/camera/media/calendar/SMS fallback features and their contextual permissions not implemented; revocation warning is dashboard-local only.
- [ ] ⏳ Android Gradle build, emulator/device/OEM, Android 14/15 projection, FGS/channel/rotation, permission denial/revocation aur accessibility testing pending.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **15 passed**; source/XML/host checks only, no Android execution.
- ✅ `android-app/tools/run_otp_host_checks.sh` — actual Kotlin OTP gate/parser passed with host clock/flow stubs; not an Android service/device test.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped**, dependency warnings; no live database.
- ⏳ Android SDK/NDK/emulator unavailable; Android Gradle JVM/instrumentation, TLS and actual permission/overlay/projection behavior not verified. An isolated JDK/Kotlin compiler ran the host check only.

## Phases 42–45 — Edge, glow and avatar checklist

- [x] ✅ Preview edge handle with touch target, drag/snap, tap-to-manual-wake **visual preview**, accessibility action source aur close/stop.
- [x] ✅ Idle tuck/dim and separate portrait/landscape side/vertical layout preferences with clamping.
- [x] ✅ Animated gradient in four narrow `FLAG_NOT_TOUCHABLE` windows, reacting to demo state; platform may still block underlying touches.
- [x] ✅ Eight explicitly labeled avatar demo states and color/pulse controls; no audio, OTP, task or backend action starts.
- [x] ✅ Pure Kotlin state/geometry host checks, Android-API compile-only checks and source wiring checks; verification limitations documented.
- [ ] ⏳ Real microphone/wake/voice/task state integration, secure capture/action auto-hide, localization aur persistent service design pending.
- [ ] ⏳ Android Gradle build, instrumentation, TalkBack, gestures, rotation/insets, touch-through, permission revocation aur OEM/device tests pending.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **16 passed**; source/XML/host checks only, no Android execution.
- ✅ `android-app/tools/run_overlay_host_checks.sh` — pure Kotlin geometry and eight-state cycle passed; no Android UI.
- ✅ `android-app/tools/run_overlay_api_check.sh` — non-Compose overlay code type-checked using third-party API 35 jar; no Android runtime/Gradle test.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped**, dependency warnings; no live database.
- ⏳ Android SDK/NDK, emulator/device, real Compose/Hilt compile, touch/OEM behavior aur actual voice integration not verified.

## Phases 46–50 — Status, preview chat and stop checklist

- [x] ✅ Hindi/Hinglish/English preview status pill; quick-chat placeholders, best-effort open app aur visible stop controls.
- [x] ✅ Existing no-frame projection session blocks and requests removal of app overlays, waits for acknowledgement and frame barrier; future action helper added.
- [x] ✅ Muted-by-default preview wake/done/confirm/error tone/haptic source; optional activity-focused double volume-down shortcut.
- [x] ✅ Floating/dashboard stop clears local OTP, requests service stops aur cooperative cancellation registry signals registered callbacks.
- [x] ✅ Pure Kotlin gate/stop/state host checks, Android-API/type-stub checks and source wiring tests; limitations documented.
- [ ] ⏳ Real recognized text/replies, real voice/task event feeds, speech/automation job cancellation and shake shortcut not implemented.
- [ ] ⏳ Actual screenshot/action integration, compositor/touch-through guarantees, Android Gradle build, real DND/volume/OEM/accessibility tests and independent safety review pending.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **17 passed**; source/XML/host checks only.
- ✅ `android-app/tools/run_overlay_host_checks.sh` — Kotlin geometry, preview language/state aur concurrent visibility gate passed.
- ✅ `android-app/tools/run_stop_host_checks.sh` — cooperative registry and foreground-volume timing host checks passed; no real jobs or Android service.
- ✅ Selected Android-facing source type-checked with a third-party API 35 jar and simplified dependency stubs; not a Gradle build or device test.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped**; dependency warnings and no live DB.
- ⏳ Android SDK/NDK, emulator/device, real screenshot pixels, sound/haptics, system volume delivery aur actual cancellation behavior unavailable/unverified.

## Phases 51–55 — Experimental microphone and wake scaffolding

- [x] ✅ Explicitly confirmed local foreground mic self-test, bounded in-memory PCM and user stop; no audio saving or uploading in this service.
- [x] ✅ Encrypted inactive future wake preferences, pure score debounce/cooldown and synthetic sound-energy endpoint logic.
- [x] ✅ Best-effort interruption stop and manual restart, candidate model/license/evaluation notes in `docs/WAKEWORD_HEY_FIRANGI_GUIDE.md`.
- [ ] ⏳ No continuous wake listener, Hey Firangi model, recognition, trained VAD, real command endpointing or reliable automatic interruption resume.
- [ ] ⏳ Official Android Gradle build, permission/lifecycle/race/recording behavior on devices, real audio accuracy, OEM/battery and privacy review pending.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **18 passed**; source/XML and host checks only.
- ✅ `android-app/tools/run_voice_host_checks.sh` — synthetic pure Kotlin ring, score-gate and energy-state checks; no real audio.
- ✅ Existing OTP, stop and overlay host checks and overlay API compile-only check passed.
- ✅ Microphone service type-checked against a third-party API 35 jar plus simplified AndroidX stubs; not a real build or Android runtime test.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped, 9 warnings**; no live DB.

## Phases 56–60 — Experimental voice and local tools

- [x] ✅ Explicit Android 12+ on-device recognition preview for en-IN/hi-IN source, bounded displayed result, stop/lifecycle/epoch checks; no backend fallback or transcript-to-command bridge.
- [x] ✅ Confirmed fixed English/Hindi TTS sample, temporary speed/pitch, provider-marked local voice selection and cooperative stop source.
- [x] ✅ Manual exact-match typed battery/settings/alarms/one-minute timer actions with review and separate confirmation; no fuzzy parsing or arbitrary app intents.
- [x] ✅ Synthetic Kotlin parser/option/stop-epoch host checks, source/XML checks and selected Android API/stub compile-only checks.
- [ ] ⏳ Full ASR/Hinglish accuracy, provider offline/privacy, TTS number/math formatter, spoken barge-in, wake bridge and complete offline actions remain missing or unverified.
- [ ] ⏳ Official Android build, actual speech/microphone/timer provider behavior, permission/lifecycle/race/stop/locale/OEM tests and independent privacy review pending. See `docs/VOICE_AND_LOCAL_TOOLS.md`.

### Verification results

- ✅ `python3 -m unittest discover -s tests -q` — **19 passed**, source/XML/host only.
- ✅ `android-app/tools/run_voice_tools_host_checks.sh` — synthetic parser, fixed-sample option and stale-consent checks; no Android runtime.
- ✅ `android-app/tools/run_recognition_fake_checks.sh` — simulated availability, permission, stale consent/result, stop, timeout and rapid restart with fake Android APIs, not real audio or OS.
- ✅ `android-app/tools/run_voice_tools_api_check.sh` — selected non-Compose sources type-checked against third-party Android API 35 jar with mic service stub; not an Android build or device test.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **350 passed, 15 skipped**, dependency warnings; no live DB.

## Phases 61–65 — Disconnected agent scaffolding

- [x] ✅ Pinned Google Gen AI SDK transport, explicit model configuration, bounded input, strict JSON parsing and mocked-provider tests; no real provider call.
- [x] ✅ Bounded process-local key pool/cooldown, auth disable, no automatic request replay and documented restart-based rotation.
- [x] ✅ Language-aware prompt and typed proposals for 20 actions; no action execution or automatic authorization.
- [x] ✅ Active-user/rate-limited `/agent/chat` and `/agent/step` placeholders fail closed with 503; do not read input or invoke provider.
- [ ] ⏳ Functional agent routes, independently trustworthy integrity policy, atomic quota/cost reservation, safe executor, privacy/consent and real provider integration pending. Self-reported hashes are not attestation.
- [ ] ⏳ Cross-worker key management, live MongoDB replica-set/failover, model availability/cost/privacy and security review pending. See `docs/GEMINI_AGENT_EXPERIMENT.md`.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **413 passed, 15 skipped, 9 warnings**; no live DB or provider.
- ✅ `python3 -m unittest discover -s tests -q` — **19 passed**, source/XML/host checks only.
- ✅ `pip check`, backend compileall and `git diff --check` passed; no production deployment, Android integration or live network verification.

## Pending phases
- [ ] **51–60:** Real offline wake-word engine/model and VAD, verified recognition and general speech output, barge-in, wake bridge aur complete offline commands (partial previews only).
- [ ] **61–70:** Functional guarded Gemini agent and execution, durable quota/usage accounting aur math (61–65 scaffolding only).
- [ ] **71–80:** Accessibility/vision automation, task state machine, confirmation guards aur privacy.
- [ ] **81–90:** Quotas, UPI orders, Brevo activation, redemption, owner ledger aur admin tools.
- [ ] **91–100:** OTA, profiling, OEM checks, security review, tests, legal, CI/release, deployment aur launch rehearsal.

## External setup and decisions — pending

- [ ] MongoDB deployment, backup aur free-tier limits confirm karna.
- [ ] Brevo transactional account, sender/domain verification, SMTP credentials aur delivery testing set up karna. Secrets repository ya chat mein share na karein.
- [ ] Gemini model availability, current pricing, input/output quota caps, privacy terms aur budget controls verify karna.
- [ ] Android release signing key, official download location aur certificate pin rotation plan establish karna.
- [ ] Offline wake-word engine/model ki licensing, training, accuracy aur device performance validate karna.
- [ ] Hosting, domain, mailbox aur provider quotas ke actual costs verify karna; ₹0 fixed hosting ek target hai, guarantee nahi.

## Progress update rule

Har phase ke baad is file mein completed work, test commands/results, skipped checks aur blockers update karo. Sirf placeholder ya unverified feature ko complete mark mat karo.
