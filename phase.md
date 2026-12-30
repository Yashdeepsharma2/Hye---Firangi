# Firangi — 100-Phase Development Roadmap

> Current progress aur remaining work ke liye [panding.md](panding.md) dekhein. Phases sequence mein implement honge; relevant build aur tests pass hone ke baad hi agla phase shuru hoga. Yeh roadmap hai, implemented features ki list nahi.

## Product rules

- App ka naam **Firangi**; Android package `com.firangi.agent`.
- **“Hey Firangi”** aur “Hye Firangi”, “Hi Firangi”, “Hai Firangi”, “Aye Firangi” sirf offline wake-phrase variants hain; app branding nahi.
- MongoDB only; no Supabase. IMEI ya hardware device identifiers collect nahi honge.
- OTP aur ₹20/₹40/₹60 plan activation codes Brevo SMTP se deliver honge; ek email par ek active phone session.
- Owner ko full purchase ledger milega. Official-build integrity checks aur invalid-app lockout planned hain.
- ₹0 fixed hosting target hai, guarantee nahi: provider limits, domain, email, AI usage aur other costs verify karne honge.
- Security checks, cost estimates aur third-party services ki limitations ko clearly document karna hai; kisi client-side check ko unbreakable protection na samjhein.

## Module 1 — Foundation, MongoDB aur Brevo SMTP (01–10)

- **Phase 01 — Repository structure: ⏳ Scaffold complete, Docker verification pending.**
  - ✅ Backend, Android, owner web, docs aur workflow directories aur specified scaffold files ban gaye.
  - ✅ Firangi branding, `com.firangi.agent` package path aur wake phrase document kiye.
  - ✅ Root README, `.gitignore`, `.env.example` aur local MongoDB Compose stub ban gaye.
  - ✅ Automated structure, branding, secret-ignore aur placeholder syntax checks pass hue; details [panding.md](panding.md) mein hain.
  - ⏳ Docker Compose configuration aur MongoDB startup verify karna pending hai: Docker is environment mein available nahi hai. Phase 01 ko poori tarah complete tab mark karenge jab yeh checks pass hon.
- **Phase 02 — FastAPI foundation: ⏳ Implementation and local tests complete; Docker build pending.**
  - ✅ FastAPI application aur basic foundation endpoint; local development mein API docs.
  - ✅ Environment settings with development defaults, masked secrets, production validation aur `.env.example`.
  - ✅ Runtime/development dependencies, non-root lightweight Dockerfile aur Docker build-context exclusions.
  - ✅ Configuration, route, validation aur secret-redaction tests; local Uvicorn smoke test.
  - ⏳ Docker image build/start verification pending: Docker is environment mein available nahi hai. SMTP aur authentication integrations future phases mein hain.
- **Phase 03 — MongoDB: ⏳ Implementation aur mocked tests complete; live integration pending.**
  - ✅ Motor client, bounded startup retries, FastAPI lifespan aur client cleanup implement kiye.
  - ✅ Requested collections ke unique, filtering aur OTP TTL indexes define kiye; email normalization helper add kiya.
  - ✅ Index, retry, error redaction, cleanup aur lifecycle unit tests pass; MongoDB requirements document kiye.
  - ⏳ Live MongoDB par index creation, uniqueness aur startup integration test pending: server available nahi tha.
- **Phase 04 — Security primitives: ⏳ Implementation aur unit tests complete; live nonce integration pending.**
  - ✅ Argon2id password hashing/verification, six-digit OTP generation aur purpose/subject-bound keyed digests with constant-time comparison.
  - ✅ UUID v4 session IDs aur strictly validated, time-limited HS256 access tokens; session authorization routes abhi pending hain.
  - ✅ MongoDB-backed nonce generation, atomic single-use consume, expiry check aur cleanup TTL index.
  - ✅ Unit tests aur security limitations document kiye; live MongoDB par concurrent nonce test pending hai.
- **Phase 05 — Brevo SMTP: ⏳ Implementation aur mocked tests complete; real delivery pending.**
  - ✅ Brevo-only SMTP with required STARTTLS/certificate validation, bounded in-memory queue aur expiry-aware retries.
  - ✅ Firangi-branded plain-text/HTML templates: signup, reset, transfer, invoice/code, owner order, expiry aur tamper alert.
  - ✅ Template escaping, queue limits, transient/permanent failures, uncertain outcomes aur lifecycle tests pass.
  - ⏳ Real Brevo sender verification, SMTP connectivity aur inbox delivery test pending; auth/billing integration future phases mein hogi.
- **Phase 06 — Initial seed: ⏳ Implementation aur mocked tests complete; live MongoDB seed pending.**
  - ✅ Explicit, idempotent owner seed with normalized email, Argon2id password hash, alert email aur owner/unlimited-quota metadata.
  - ✅ Firangi app settings, configurable model/UPI fields aur unpublished initial release placeholder insert-only upserts se add hote hain.
  - ✅ Existing owner/password/settings overwrite nahi hote; invalid configuration, conflicts aur partial-failure recovery ke tests pass.
  - ⏳ Isolated live MongoDB par seed aur idempotency test pending. Owner login, quota enforcement, plans aur official release future phases mein hain.
- **Phase 07 — Plan seed: ⏳ Implementation aur mocked tests complete; live MongoDB seed pending.**
  - ✅ Starter ₹20, Pro ₹40, Ultra ₹60 aur owner-only ₹0 ke inactive plan records aur monthly task/token, step, camera/PDF planning caps.
  - ✅ Existing plans ke prices aur quotas reseed par preserve; restricted owner-plan check aur partial-seed recovery tests.
  - ✅ Cost assumptions aur owner unlimited access ki limitations document ki; plan activation aur quota enforcement future phases mein hain.
  - ⏳ Isolated live MongoDB par seed aur idempotency test pending; caps abhi enforce nahi ho rahe.
- **Phase 08 — Data models: ⏳ Implementation aur unit tests complete; live MongoDB verification pending.**
  - ✅ User, owner, plan, order, OTP, activation code, usage, tamper aur release ke Pydantic storage models; unknown fields reject hote hain.
  - ✅ Email normalization, UTC dates, protected hash/session serialization aur seeded-record/BSON compatibility checks.
  - ✅ Hardware identifier fields nahi; plan owner access aur quota shape validate ki, lekin authorization/enforcement abhi implemented nahi hain.
  - ⏳ Live MongoDB roundtrip aur future routes/repositories mein model validation integrate karna pending hai.
- **Phase 09 — Rate limiting: ⏳ Implementation aur mocked tests complete; live MongoDB aur route integration pending.**
  - ✅ MongoDB-backed atomic sliding-window buckets, per-IP/per-email policies aur keyed bucket identifiers; Redis ki zarurat nahi.
  - ✅ Fail-closed 429/503 guard helper, Retry-After, TTL index aur concurrent/failure tests.
  - ✅ Signup initiation par OTP-send guard integrate hua; malformed input validation pehle hoti hai.
  - ✅ Signup verification, resend aur login routes par guards integrate hue; live MongoDB pipeline/concurrency test aur future routes pending hain.
  - ⏳ Provider-wide send budgets, trusted-proxy configuration aur OTP resend cooldown abhi implemented nahi hain.
- **Phase 10 — Errors and health: ⏳ Implementation aur mocked tests complete; live MongoDB verification pending.**
  - ✅ Structured JSON errors, safe messages, server-generated request IDs aur Retry-After handling.
  - ✅ Strict allowlist-based JSON application logger; raw message/exception details aur arbitrary extras omit hote hain.
  - ✅ `/health` uptime, maintenance aur latest published release ka minimum APK version report karta hai; missing/invalid data par 503.
  - ⏳ Live MongoDB health test aur deployment/proxy log audit pending; maintenance enforcement future phase mein hai.

## Module 2 — Email auth aur single-session lock (11–20)

- **Phase 11 — Signup: ⏳ Implementation aur mocked tests complete; live MongoDB/Brevo delivery aur recovery pending.**
  - ✅ Validated signup request, Argon2id password hash, unverified user aur 10-minute keyed OTP digest; signup initiation par session nahi banta.
  - ✅ Rate limit aur bounded password hashing; generic duplicate response, unique email, best-effort cleanup aur unverified-account TTL.
  - ✅ Brevo volatile queue integration aur mocked failure/concurrency tests; 202 sirf queue acceptance hai, delivery guarantee nahi.
  - ⏳ Live MongoDB/index and real Brevo inbox test, durable delivery recovery aur account enumeration/abuse hardening pending.
- **Phase 12 — Signup verification: ⏳ Implementation aur mocked tests complete; live replica-set/Brevo verification pending.**
  - ✅ OTP purpose, user binding, expiry, single-use aur five-attempt limit; per-IP/email rate guard.
  - ✅ MongoDB transaction mein OTP consume, email verification, TTL expiry field removal aur first one-hour session/token issuance.
  - ✅ Best-effort Brevo welcome queue aur mocked concurrency, rollback, expiry aur fail-closed tests.
  - ⏳ MongoDB replica set par live transaction, failover, TTL races aur real welcome delivery test; standalone Compose verification ke liye supported nahi.
  - ⏳ Session authorization, lost-response recovery aur durable email future phases/work hain; production ke liye ready nahi.
- **Phase 13 — OTP resend: ⏳ Signup resend implementation aur mocked tests complete; live replica-set/Brevo verification pending.**
  - ✅ Signup OTP resend par server-time 60-second cooldown aur shared 3/hour per-email, 20/hour per-IP request limits.
  - ✅ Transactional generation-based invalidation, 10-minute hashed OTP, legacy generation-zero compatibility aur volatile Brevo queue integration.
  - ✅ Mocked concurrency, verification race, rollback, cooldown, collision, legacy aur queue-failure tests.
  - ⏳ Live replica-set/failover/TTL-race aur Brevo inbox tests; durable mail, account recovery aur provider-wide abuse controls pending.
  - ✅ Phase 18 mein reset ke liye separate OTP request flow add hua; Phase 15 mein transfer ka password-authenticated flow hai.
- **Phase 14 — Login lock: ⏳ Implementation aur mocked tests complete; live MongoDB verification pending.**
  - ✅ Rate-limited password login, bounded Argon2 verification aur atomic one-session issuance; explicitly expired session replace par version increment.
  - ✅ Valid credentials ke baad existing session par 409 `SESSION_ALREADY_ACTIVE`, UTC-hour-masked start time aur fixed-choice friendly phone label.
  - ✅ Signup verification ke first session ke liye bhi optional friendly label aur start time; hardware identifier collect nahi hota.
  - ⏳ Live MongoDB concurrency/failover, proxy aur end-to-end auth test pending; Phase 16 guard ka live verification aur robust lost-response recovery pending hain.
- **Phase 15 — Session transfer: ⏳ Implementation aur mocked tests complete; live replica-set/Brevo aur revocation enforcement pending.**
  - ✅ Password dono steps par verify; session-bound 10-minute OTP, attempt limit, rate limits aur cooldown ke saath Brevo queue mein jata hai.
  - ✅ Transaction mein OTP consume aur database session ID/version replace; competing transfers aur stale codes fail closed.
  - ✅ Successful commit ke baad best-effort security-alert email aur mocked authentication, concurrency, rollback aur mail-failure tests.
  - ✅ Phase 16 dependency ka mocked test transfer ke baad guarded route par purana token reject karta hai; dependency har future protected route par lagana zaroori hai.
  - ⏳ Live replica-set/failover aur real Brevo OTP/alert delivery test pending.
- **Phase 16 — Active-session dependency: ⏳ Implementation aur mocked tests complete; live replica-set verification pending.**
  - ✅ Bearer token validation ke baad fresh MongoDB user, ban, current session ID/version aur expiry check; mismatch par 401 `SESSION_REVOKED`.
  - ✅ `/auth/session` aur `/auth/logout` par dependency integrated; mocked transfer/logout ke baad old token reject hota hai.
  - ✅ Bounded primary linearizable read, no stale fallback, sanitized 401/503, strict headers aur mocked timeout/failure tests.
  - ⏳ Live replica-set/failover, index/query aur concurrent in-flight tests pending; har future protected route ko dependency explicitly lagani hogi.
- **Phase 17 — Logout: ⏳ Implementation aur mocked tests complete; live replica-set verification pending.**
  - ✅ Guarded `POST /auth/logout` current session ID/expiry/metadata atomically clear karta hai aur version increment karta hai.
  - ✅ Stale logout naya transferred session clear nahi karta; pending old-session OTP aur old token mocked checks mein reject hote hain.
  - ✅ Majority-write, expiry/state compare-and-set aur masked failure/unknown-outcome behavior ke tests.
  - ⏳ Live MongoDB replica-set/failover aur transfer/logout race verification pending; future protected routes par guard aur atomic write predicates zaroori hain.
- **Phase 18 — Password reset: ⏳ Implementation aur mocked tests complete; live replica-set/Brevo verification pending.**
  - ✅ Brevo OTP request/confirmation, cooldown, generation, expiry, attempt limits aur generic response.
  - ✅ Transaction mein OTP consume, password replace aur current session/version invalidate; stale login aur transfer mocked checks mein reject.
  - ⏳ Live MongoDB concurrency/failover, actual email delivery, recovery aur security review pending.
- **Phase 19 — Owner login: ⏳ Implementation aur mocked tests complete; live MongoDB/Brevo aur owner authorization pending.**
  - ✅ MongoDB-seeded owner credentials, bounded password verification aur 15-minute owner-scoped token.
  - ✅ Optional email OTP factor, generation/session/credential binding, atomic consume aur shared rate limits.
  - ✅ Phase 20 mein owner authorization guard add hua; owner logout, live replica-set, Brevo, security aur recovery review pending.
- **Phase 20 — Session cleanup and guards: ⏳ Implementation aur mocked tests complete; live MongoDB verification pending.**
  - ✅ User 30-minute aur owner 10-minute idle expiry, server-time activity touch aur bounded cleanup.
  - ✅ Owner-only guard/router, current session/version checks aur user/owner role separation.
  - ⏳ Live replica-set/failover/concurrency/load tests, owner logout aur security review pending.

## Module 3 — Android shell aur integrity (21–32)

- **Phase 21 — Android scaffold: ⏳ Source scaffold complete; Android build/device verification pending.**
  - ✅ Kotlin, Compose Material 3, Hilt, Gradle Kotlin DSL, minSdk 26/targetSdk 35 aur dev/prod flavors with debug/release build types.
  - ⏳ JDK, SDK/NDK, Gradle dependency resolution, actual build aur emulator verification pending.
- **Phase 22 — Branding and release config: ⏳ Source complete; release/device verification pending.**
  - ✅ Firangi launcher, English/Hindi strings, backup/transfer exclusions, cleartext disabled aur release R8/resource shrinking rules.
  - ⏳ Merged manifest, backup/restore, R8, signing aur APK verification pending.
- **Phase 23 — Secure storage: ⏳ Source aur instrumentation tests added; device verification pending.**
  - ✅ Keystore-backed encrypted token, language aur wake sensitivity storage with fail-closed errors.
  - ⏳ Real Keystore, invalidation, process/backup recovery aur instrumentation tests pending; auth integration later.
- **Phase 24 — Network security: ⏳ Fail-closed source/config complete; real pins and TLS verification pending.**
  - ✅ HTTPS-only configured OkHttp client, distinct primary/backup SPKI pin requirements aur rotation guide.
  - ⏳ Real backend domain/pins, TLS handshake, negative/rotation tests aur Android release build pending.
- **Phase 25 — Native guard scaffold: ⏳ Source aur host C++ check complete; NDK/device verification pending.**
  - ✅ CMake/JNI public configuration scaffold; native strings ko secret ya integrity proof nahi mana gaya.
  - ⏳ Android NDK/ABI/JNI/R8/emulator verification aur actual integrity signals later phases mein pending.
- **Phase 26 — Native integrity signals: ⏳ Source/host check complete; NDK/device verification pending.**
  - ✅ Native signer-digest comparison, self-tracing aur limited instrumentation indicators; explicitly heuristic.
  - ⏳ Android JNI, actual devices, false positives aur robustness verify karna.
- **Phase 27 — Android integrity guard: ⏳ Source complete; Android build/release verification pending.**
  - ✅ Package, signer, debuggable/debugger, native heuristics aur bounded DEX digest checks; release metadata required.
  - ⏳ Real signer/DEX metadata, split APK support, emulator/device tests aur independent attestation pending.
- **Phase 28 — Backend integrity gate: ⏳ Experimental metadata comparison/mocked tests complete; attestation aur live MongoDB pending.**
  - ✅ Session-bound short-lived single-use nonce aur published package/version/APK/signer/DEX metadata comparison.
  - ✅ Matching report explicitly unattested hai; no other route grants access based on client claims.
  - ⏳ Android transport integration, trusted attestation, release pipeline aur live concurrency/failover verification pending.
- **Phase 29 — Tamper response: ⏳ Experimental logging/alert source aur mocked tests complete; live verification pending.**
  - ✅ Rejected report par fixed reason, time, version, pseudonymous subject, TTL aur throttled best-effort owner alert.
  - ✅ Integrity check request 403 reject hota hai; spoofable reports se account ban ya broad authorization nahi.
  - ⏳ Live MongoDB/TTL, Brevo delivery, abuse/privacy review aur client integration pending.
- **Phase 30 — Invalid APK screen: ⏳ Source complete; Android build/device verification pending.**
  - ✅ Local release checks par blocked screen, reason, back interception, configurable GitHub release link aur exit.
  - ⏳ Real official URL/signing, accessibility/OEM/device tests aur backend response integration pending; screen tamper-proof nahi.
- **Phase 31 — App shell: ⏳ Experimental source complete; Android build/end-to-end pending.**
  - ✅ Startup session check, login, signup/OTP/resend, password reset, transfer dialog, owner login/OTP aur role-specific placeholder home.
  - ⏳ Full navigation, accessibility, real TLS/backend/mail aur device tests pending; real accounts ke liye ready nahi.
- **Phase 32 — Session interceptor: ⏳ Source complete; device/integration testing pending.**
  - ✅ Tagged authenticated requests par exact revoked/invalid-token codes se local logout aur exact invalid-app response se local lockout.
  - ⏳ Android integrity reporting, real TLS, lifecycle/race/security testing aur server route authorization pending.

## Module 4 — Permissions aur background reliability (33–40)

- **Phase 33 — Permission dashboard: ⏳ Source complete; emulator/OEM testing pending.**
  - ✅ Microphone, notifications aur overlay live status cards, Hinglish explanations aur app-settings shortcut.
  - ⏳ Accessibility, channels, OEM variations aur Android devices par status/UX verification pending.
- **Phase 34 — Microphone and notifications: ⏳ Source complete; runtime tests pending.**
  - ✅ Explicit opt-in rationale aur microphone/Android 13+ notification permission requests; Settings fallback.
  - ⏳ Denial/permanent denial, API-level differences, OEM UI aur real device verification pending; no audio recording implemented.
- **Phase 35 — Overlay permission: ⏳ Source complete; emulator/OEM testing pending.**
  - ✅ User-guided overlay Settings shortcut aur resume par OS status refresh.
  - ⏳ Device/OEM Settings behavior pending; overlay service abhi implemented nahi.
- **Phase 36 — Accessibility: ⏳ Setup-only source; Android verification pending.**
  - ✅ System-bound service/config, status aur setup guide; content retrieval aur actions disabled.
  - ⏳ Real device binding, accessibility UX, policy/security review aur later automation pending.
- **Phase 37 — Notification listener: ⏳ Experimental source; device/privacy review pending.**
  - ✅ Explicit short-lived in-memory user task, chosen package gate, one-result OTP display, cancellation aur broad-access disclosure.
  - ⏳ Device/lifecycle/revocation tests, package identity verification aur actual assistant task integration pending.
- **Phase 38 — Screen capture: ⏳ Consent/lifecycle scaffolding only; actual frame capture pending.**
  - ✅ Fresh Android consent, foreground projection service, stop/resize callbacks aur one virtual-display session source.
  - ⏳ No output surface or frames; actual capture, Android 14/15 lifecycle, privacy and device verification pending.
- **Phase 39 — Foreground service and OEM guidance: ⏳ Experimental projection service/source guidance; device tests pending.**
  - ✅ MediaProjection foreground type, ongoing notification pause/stop, optional battery settings explanation aur OEM guidance.
  - ⏳ Real FGS restrictions, notifications/channel behavior, vendor auto-start aur policy verification pending; no automatic exemption.
- **Phase 40 — Optional permissions: ⏳ Partial; feature-specific requests/fallback pending.**
  - ✅ Optional feature disclosure aur in-dashboard in-memory permission-revocation warning for currently implemented permissions.
  - ⏳ Contacts/calls/camera/media/calendar features and SMS fallback not implemented or requested; policy review and revocation handling at each future use pending.

## Module 5 — Edge handle aur overlay UI (41–50)

- **Phase 41 — Overlay service: ⏳ Short-lived preview source; Android verification pending.**
  - ✅ Explicitly started non-exported WindowManager/Compose preview, lifecycle owners, rotation clamping, close/timeout cleanup.
  - ⏳ Persistent background reliability, permission revocation, rotation, OEM/device and accessibility testing pending; Phase 42 adds an experimental edge handle.
- **Phase 42 — Edge handle: ⏳ Preview source; real wake and device verification pending.**
  - ✅ Slim draggable, left/right snap, touch target aur accessibility actions; tap opens a clearly labeled manual-wake preview.
  - ⏳ No microphone/voice engine starts; real wake integration, gesture navigation aur Android/device testing pending.
- **Phase 43 — Edge tuck: ⏳ Preview source; device verification pending.**
  - ✅ Idle dim/tuck aur separately saved portrait/landscape side and normalized position, with clamping.
  - ⏳ Insets, foldables, gesture conflicts, persistence/rotation and actual accessibility/device testing pending.
- **Phase 44 — Glow border: ⏳ Visual preview only; real voice and touch verification pending.**
  - ✅ Animated gradient in four narrow non-touchable overlay windows reacting to demo avatar state.
  - ⏳ Real voice-state wiring, Android touch/obscuring behavior, capture safety and device verification pending; passthrough not guaranteed.
- **Phase 45 — Avatar states: ⏳ Visual preview source; real state integration/device testing pending.**
  - ✅ Eight labeled demo states with color/pulse and cycling controls; no voice, OTP or task actions.
  - ⏳ Authoritative voice/task/OTP/confirmation state integration, localization and device/accessibility verification pending.
- **Phase 46 — Status pill: ⏳ Preview source; live state/device verification pending.**
  - ✅ Hindi/Hinglish/English preview status pill below avatar, changes with demo state and selected language.
  - ⏳ No real voice/task state feed; accessibility, translations and Android device tests pending.
- **Phase 47 — Quick chat: ⏳ Preview only; real recognition/replies pending.**
  - ✅ Labeled transcript/response placeholders, open-app action aur prominent stop control.
  - ⏳ No recognition, generated reply, chat transport or actual assistant integration; device and security tests pending.
- **Phase 48 — Capture safety: ⏳ Partial source; actual screenshots/actions and device verification pending.**
  - ✅ Projection session holds a fail-closed overlay blocker and waits for removal/barrier; future protected-action helper added.
  - ⏳ No captured frames or actual action integration; touch-through/compositor guarantees not established.
- **Phase 49 — Feedback: ⏳ Preview source; live events/device testing pending.**
  - ✅ Muted-by-default optional preview tones/haptics for wake/done/confirm/error; system ringer respected.
  - ⏳ Real voice/task events, DND/audio/haptic device tests and accessibility review pending.
- **Phase 50 — Emergency stop: ⏳ Partial source; actual speech/automation cancellation pending.**
  - ✅ Floating/dashboard stop requests local overlay/projection stop, clears OTP and signals registered cooperative callbacks.
  - ✅ Optional double volume-down only while activity focused; off by default. Shake not implemented.
  - ⏳ No real voice or automation jobs exist/register; global shortcut, reliable cancellation, races, device and safety review pending.

## Module 6 — Offline wake word aur voice (51–60)

- **Phase 51 — Wake service: ⏳ Partial experimental source; continuous wake listening pending.**
  - ✅ Explicitly initiated foreground microphone self-test, bounded local buffer, stop and deadline source; no audio upload or idle listener.
  - ⏳ Android lifecycle/privacy/device validation and actual wake service remain pending.
- **Phase 52 — Keyword model: ⏳ Research only; model unavailable.**
  - ✅ Candidate libraries, licensing considerations and evaluation plan documented; no phrase model selected, trained or integrated.
- **Phase 53 — Wake settings: ⏳ Partial source; no detection connected.**
  - ✅ Encrypted future sensitivity/variant/debounce/cooldown preferences, score-gate scaffold and user-confirmed 10-second local mic test.
  - ⏳ Settings do not recognize any phrase; Android build and real-device self-test unverified.
- **Phase 54 — Audio interruptions: ⏳ Best-effort partial source.**
  - ✅ Test stops on some reported call/recording/mute conflicts; manual restart required.
  - ⏳ Detection is incomplete; actual wake-listener pause/resume and OEM validation pending.
- **Phase 55 — Voice activity detection: ⏳ Heuristic only; real VAD pending.**
  - ✅ Uncalibrated sound-energy/onset/silence endpoint state for the self-test, synthetic host tests only.
  - ⏳ Not speech detection or command endpointing; trained VAD integration and real-audio evaluation pending.
- **Phase 56 — Speech recognition: ⏳ Experimental preview source; device verification pending.**
  - ✅ Explicit one-shot Android 12+ on-device recognizer request for en-IN/hi-IN, consent, timeout/cancel and bounded in-memory result; no transcript-to-command bridge.
  - ⏳ Hinglish/model availability, provider privacy, accuracy and real Android behavior unverified; optional backend fallback not implemented.
- **Phase 57 — Text-to-speech: ⏳ Experimental fixed-sample source.**
  - ✅ Consent-based English/Hindi sample with temporary speed/pitch, provider-marked local voice selection and stop controls.
  - ⏳ No general TTS, Indian-number/₹/math formatter or verified offline/provider guarantees; real output untested.
- **Phase 58 — Barge-in: ⏳ Manual cancellation only.**
  - ✅ Speech/recognition preview stop, activity pause and cooperative emergency stop hooks; mutually exclusive manual starts.
  - ⏳ Spoken Stop/Ruko/wake detection, reliable interruption and automatic microphone reopen not implemented.
- **Phase 59 — Wake-to-screen bridge: ⏳ Pending; preview only.**
  - ✅ Existing manual avatar/edge visual preview remains separate from the manual speech tools.
  - ⏳ No wake model, wake-triggered screen/chime/recognition, actual voice task modes or integrated lifecycle.
- **Phase 60 — Offline commands: ⏳ Partial manual typed actions.**
  - ✅ Exact allowlisted English/Hindi/Hinglish phrases with separate confirmation: battery, system Wi-Fi/Bluetooth/sound/display settings, alarms and one-minute timer intent.
  - ⏳ No voice-driven actions, flashlight, arbitrary app open, direct volume/brightness/connectivity change or free-form timers; system/provider behavior and Android execution unverified.

## Module 7 — Gemini brain aur math (61–70)

- **Phase 61 — Gemini gateway: ⏳ Experimental disconnected source.**
  - ✅ Pinned server SDK, separate explicit chat/step model configuration, bounded text and mocked transport tests.
  - ⏳ No production route invokes it; provider compatibility, costs, privacy and live calls unverified.
- **Phase 62 — API key pool: ⏳ Process-local experimental source.**
  - ✅ Server-only bounded key leases, fixed 429 cooldown, auth disable, no automatic replay and documented restart rotation.
  - ⏳ No distributed coordination, durable cooldown, hot rotation or provider-project quota enforcement.
- **Phase 63 — Prompt builder: ⏳ Partial experimental source.**
  - ✅ Firangi identity, language selection, separated untrusted user data and strict response contract.
  - ⏳ Prompts do not guarantee grounding, consent or prompt-injection resistance; no real screens integrated.
- **Phase 64 — Action schema: ⏳ Validated proposals only.**
  - ✅ Typed strict schemas for TAP, LONG_PRESS, DOUBLE_TAP, TYPE, SWIPE, SCROLL, BACK, HOME, OPEN_APP, SEARCH_WEB, READ_OTP, SCREENSHOT, SOLVE_MATH, FIND_FILE, SHARE_FILE, SPEAK, ASK_CONFIRM, WAIT, DONE and FAIL.
  - ⏳ No action executor or authorization/grounding; schema validation is not permission or safety.
- **Phase 65 — Agent endpoints: ⏳ Fail-closed placeholders.**
  - ✅ `/agent/step` and `/agent/chat` perform active-user and rate-limit checks, then return 503; they never invoke a model.
  - ⏳ Real attestation, atomic quota/cost reservation, input validation and functional agent integration remain missing. Client-reported integrity is not attestation.
- **Phase 66 — Context:** Bounded conversation history aur per-user active-task memory.
- **Phase 67 — Image efficiency:** On-device screenshot compression/cropping aur plan-based resolution.
- **Phase 68 — Math and study:** Hindi/English arithmetic, algebra, percentages, GST/EMI aur study answers with spoken and step-by-step views.
- **Phase 69 — Planner recovery:** Failed navigation, obstructing popups aur unchanged screens par bounded recovery.
- **Phase 70 — Usage accounting:** Per-request model, input/output tokens, estimated cost aur latency MongoDB mein log karna.

## Module 8 — Automation, vision aur safety (71–80)

- **Phase 71 — UI tree:** Accessibility nodes ko bounded compact JSON mein serialize karna.
- **Phase 72 — Hybrid grounding:** Accessibility nodes aur vision coordinates combine karna.
- **Phase 73 — Action executor:** Gestures, scrolling, navigation aur settle delays.
- **Phase 74 — Text and app matching:** Unicode input, safe fallback aur fuzzy app matching.
- **Phase 75 — CAPTCHA helper:** Screen capture se CAPTCHA crop karna, backend Gemini Vision se text decode karke field mein fill karna; service rules aur user consent ka respect karna.
- **Phase 76 — OTP extraction:** Sirf active waiting window mein local notification extraction; OTP persist na karna.
- **Phase 77 — Recovery and sharing:** Browser/form recovery aur task downloads ke liye file share flow.
- **Phase 78 — Task state machine:** Observe → Think → Act → Verify, step caps, loop detection, status aur abort.
- **Phase 79 — Risk guard:** Payments, calls, deletions, IDs aur ambiguous recipients se pehle user confirmation; masked/full ID choice aur PDF password reminders.
- **Phase 80 — Document and privacy UI:** Camera math, PDF reader/translator, task history aur sensitive-data redaction.

## Module 9 — Plans, billing aur owner admin (81–90)

- **Phase 81 — Quotas:** Monthly tasks, model tokens aur step caps; owner bypass; exhausted plan par clear response.
- **Phase 82 — Activation codes:** Unique single-use email-locked plan codes; stored code hashes aur order link.
- **Phase 83 — UPI orders:** Plan listing, QR/UTR submission aur Brevo owner alert with buyer and order details.
- **Phase 84 — Approval:** Owner approve/reject, approved order par code generation aur buyer ko Brevo invoice/code.
- **Phase 85 — Redemption:** Verified buyer email ke liye single-use code redeem; plan activation/extension, order update aur confirmation.
- **Phase 86 — Plans UI:** ₹20/₹40/₹60 cards, quota, expiry, UPI/UTR form, redemption aur purchase history.
- **Phase 87 — Expiry:** Expired plans roll over/stop aur expiry reminders via Brevo.
- **Phase 88 — Owner login UI:** Settings se owner login aur owner access.
- **Phase 89 — Purchase ledger:** Buyer, plan, amount, UTR, status, dates, code status aur filters; revenue, estimated AI cost aur net metrics; approval queue.
- **Phase 90 — Owner controls:** Sessions, bans, plan gifts/extensions, prices/quotas, keys/models, tamper logs, announcements, maintenance, CSV aur optional static web panel.

## Module 10 — Updates, tests aur launch (91–100)

- **Phase 91 — OTA updates:** MongoDB release metadata aur GitHub Releases APK; install prompt se pehle download SHA-256 verify.
- **Phase 92 — Performance profiling:** Memory, battery aur wake-word idle usage; bitmap, ImageReader aur MediaProjection cleanup.
- **Phase 93 — OEM compatibility:** Samsung, Xiaomi/HyperOS, Oppo/Realme aur Vivo par permissions, accessibility, wake, overlay aur listener checks.
- **Phase 94 — Security self-audit:** Release secret exposure, signing/integrity lockout, TLS pinning aur single-session behavior ki authorized validation; findings aur limitations document karna.
- **Phase 95 — Backend tests:** Auth, transfer, integrity rejection, approval/redemption, quotas, owner bypass aur Gemini failure recovery.
- **Phase 96 — Android tests:** Wake variants/debounce, integrity guard, session handling, OTP extraction, tree bounds, risk confirmation aur task loop limits.
- **Phase 97 — Legal:** Accessibility disclosure, privacy policy aur terms, including local wake audio, session policy aur sensitive-data handling.
- **Phase 98 — CI and release:** Backend CI aur signed Android build/release workflows; secrets in GitHub Secrets; release APK/certificate/DEX hashes publish.
- **Phase 99 — Deployment:** MongoDB Atlas backup, Brevo sender/domain authentication, suitable free-tier backend aur monitoring; actual provider limits/costs verify karna.
- **Phase 100 — Launch rehearsal:** Install → signup/OTP → session lock → wake/assistant → UPI order → owner approval → Brevo code → redemption → ledger/profit → support; results document karna.
