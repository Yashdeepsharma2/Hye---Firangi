# Firangi — Pending Work & Progress

Pura 100-phase roadmap: [phase.md](phase.md).

## Saara baaki kaam — ek consolidated checklist

**Latest partial progress:** Bounded auth/integrity JSON aur calculator intake ab `1e999` jaise valid JSON numbers ko reject karte hain agar Python float infinity ban jaaye; finite-float aur nested/HTTP regression tests add hain. Disconnected context-memory prototype mein task retention original token/session deadline se cap hai, refreshed principal us task ko extend nahi karta, aur wall/monotonic clock cases test hue; cleanup abhi lazy hai aur revocation/integration nahi hui. Signup verification/resend ke eligible-user queries mein scalar BSON-type guards add hue, taaki malformed array/incorrect-type fields normal account flags jaise match na hon; verification ke final user update par bhi wahi guards hain. Valid missing-generation legacy aur initial cooldown cases ke fake tests pass hain. Actual Motor + scripted-wire tests signup transaction commands aur health/integrity grouped reads cover karte hain; Motor Future ko `TaskGroup` coroutine wrapper se await karne ki compatibility fix hui. Scripted replies real MongoDB query/transaction/failover execute nahi karte; live legacy/BSON/replica verification abhi pending hai. Signed-in users ke liye experimental read-only account profile endpoint aur explicitly loaded Android screen source add hue: current-session recheck, alag rate limit, minimal fields aur pause par UI clearing. Editing/deletion/admin features add nahi hue. Fake DB/HTTP aur Kotlin presentation checks pass hain; live replica-set aur Android build/device/privacy verification pending hain. Calculator ke signed equations aur EMI rounding fix, aur auth/integrity request bounds pehle add hue. Disposable replica CI job configured hai, lekin Docker unavailable hone se hosted/container run abhi nahi hua. Latest local verification: backend 765 passed / 17 skipped (including live MongoDB tests), source checks 31 passed; selected Kotlin host/fake checks and non-Compose compile-only checks passed, `pip check`, Python compile aur `git diff --check` passed; 9 backend warnings hain. Mock/host/local tests ko real replica-set, Android/device, provider, localization ya financial approval na samjho. Details: [user profile](docs/USER_PROFILE.md), [math contract](docs/MATH_TOOL.md), [request bounds](docs/REQUEST_BOUNDS.md), [CI status](docs/TEST_AND_RELEASE_STATUS.md). Incomplete phases neeche pending hi hain.

**Status:** 100 phases review ho chuke hain, lekin product complete ya launch-ready **nahi** hai. Neeche har phase ka abhi ka pending kaam ek jagah diya hai. Kuch code sirf prototype, local test, mock ya draft hai—use completed feature mat samjho. Neeche ke purane phase-wise progress sections historical record hain; agar unmein purani baat ho to current consolidated checklist aur code ko dekhein.

**Priority/dependency:** pehle Android build + isolated backend/MongoDB + authentication verify karo; phir consent/security/quota safeguards; phir voice/assistant aur safe automation; uske baad billing/owner workflows; sabse last signed release, deployment aur launch rehearsal. Kuch tasks parallel ho sakte hain. Jab tak blockers close nahi hote, real accounts, personal data, secrets ya payments use na karo.

### 01–10: Foundation, database aur email

- [ ] **Phase 01 — Repository:** Docker Compose configuration aur local MongoDB startup verify karo; scaffold aur ignore rules ko actual release/deployment environment ke saath check karo.
- [ ] **Phase 02 — Backend foundation:** Shutdown ab initialized services ko earlier close failure ke baad bhi close karne ki koshish karta hai; fake lifecycle tests add hain. Backend Docker image build/run karo; production configuration, dependency compatibility, non-root startup aur service health ko deployment environment mein verify karo.
- [ ] **Phase 03 — MongoDB:** Unexecuted CI job disposable single-node replica set ke liye configured hai; hosted run inspect karo. Isolated live server par collection/index creation, uniqueness, TTL behavior, startup retry aur existing-index conflicts test karo; transaction-backed flows ke liye replica set use karo.
- [ ] **Phase 04 — Security foundations:** Live database par nonce expiry, single-use concurrency, race/failover aur configuration/secret rotation verify karo; sensitive endpoints ke liye independent security review karao.
- [ ] **Phase 05 — Brevo mail:** Unexpected SMTP/queue failures ab unknown outcome maane jaate hain aur auto-retry nahi hote; fake tests add hain. Sender/domain aur SPF/DKIM configure karke real test inbox delivery, bounce/reject, retry aur uncertain delivery behavior verify karo; durable outbox/recovery abhi pending hai.
- [ ] **Phase 06 — Initial seed:** Isolated MongoDB par owner/settings/release seed, rerun/idempotency, partial failure aur conflict recovery test karo; safe owner bootstrap aur credential rotation procedure banao.
- [ ] **Phase 07 — Plan seed:** Inactive plan records aur preserve-on-reseed behavior live DB par verify karo; real prices, limits, activation aur owner access policy decide/implement karo. Sample plans quota enforce nahi karte.
- [ ] **Phase 08 — Storage models:** Live MongoDB/BSON roundtrip, indexes, sensitive-field handling aur validation ko future repositories/routes ke saath test karo; models khud authorization ya payment enforcement nahi hain.
- [ ] **Phase 09 — Rate limiting:** Current auth/integrity JSON-model routes par 16 KiB/5 second bounded intake + duplicate-key, nonfinite JSON (float-overflow notation samet) aur ambiguous framing guards add hain; ye edge limits ya global provider budget nahi hain. Live concurrent MongoDB pipeline/failover aur trusted proxy/IP behavior test karo; har future endpoint, provider-wide send budget, edge abuse controls aur relevant cooldowns cover karo. Existing guards multiple routes par hain, sab future routes par automatic nahi.
- [ ] **Phase 10 — Errors/health:** API responses/errors par forced no-store, selected auth/integrity request bounds aur timeout/size/media errors ke generic codes add/test hain; proxy behavior unverified hai. Concurrent health reads Motor Futures ke saath coroutine-wrapped hain; scripted driver reads aur failure/cancellation ke fake tests add hain; live health/read failure, maintenance policy enforcement, proxy/hosting logs aur redaction review karo; monitoring/alerting aur production error handling verify karo.

### 11–20: Signup, sessions aur owner access

- [ ] **Phase 11 — Signup:** Isolated DB + Brevo par signup, duplicate/enumeration/timing, abuse, cleanup aur lost/delayed email recovery test karo; reliable delivery implement karo.
- [ ] **Phase 12 — Signup verification:** Eligible-account type guards aur actual Motor scripted-wire transaction tests add hain, live DB behavior unverified hai. Replica-set par OTP consume + email verify + first-session transaction, TTL race, failover, duplicate confirmation aur lost-response recovery verify karo.
- [ ] **Phase 13 — OTP resend:** Eligible-account/cooldown field type guards aur fake malformed-record tests add hain; live BSON/legacy compatibility verify karo. Concurrent resend/verify, cooldown, shared limits, generation invalidation, provider-wide abuse aur real inbox delivery/recovery test karo.
- [ ] **Phase 14 — Login lock:** Live atomic one-session issuance, simultaneous logins, expiry/idle boundary, conflict UX, failover aur recovery test karo.
- [ ] **Phase 15 — Session transfer:** Password + email OTP flow, stale/old-token rejection, transfer/logout/reset races, OTP delivery aur lost-response recovery live replica set par test karo.
- [ ] **Phase 16 — Active-session guard:** User/owner guards ke actual Motor driver ke saath simulated wire read/touch/error tests add hain; real replica semantics verified nahi. Har future protected route par guard lagao; sensitive writes mein current session/version/account state ko atomic check karo. In-flight work/streams ke rechecks aur pre-auth edge limits design karo.
- [ ] **Phase 17 — Logout:** Real logout/transfer/cleanup races aur stale-token rejection test karo; offline/local sign-out aur uncertain server revocation ka recovery UX complete karo. Experimental owner logout mein Motor `update_one` ka unsupported `maxTimeMS` keyword remove kiya; user/owner logout ke actual driver + simulated wire tests add hain. Role-specific Android wiring hai; real replica race/failover aur device tests pending hain.
- [ ] **Phase 18 — Password reset:** Replica-set par reset/login/transfer concurrency, replay, session revocation, TTL, failover, rate limiting aur real mail delivery/security review complete karo.
- [ ] **Phase 19 — Owner login:** Fresh owner authentication/optional 2FA, actual mail delivery, lockout/recovery, credential/2FA change procedure aur experimental owner logout ko live verify karo.
- [ ] **Phase 20 — Cleanup/owner guard:** Idle expiry aur cleanup/touch/login races, multiple workers, indexes/sharding, role isolation aur load/failover live test karo; owner business routes aur atomic authorization pending hain.

### 21–32: Android app, network aur integrity

- [ ] **Phase 21 — Android build:** Official JDK 17, Android SDK/NDK, CMake, Gradle dependencies aur emulator/device se dev/prod builds aur unit/instrumentation tests chalao; host Kotlin checks full build nahi hain.
- [ ] **Phase 22 — Release configuration:** Merged manifest, branding/translations, backup/restore, R8/resource shrinking, signing aur final APK/device behavior verify karo.
- [ ] **Phase 23 — Secure storage:** Android Keystore/encrypted preferences ka device test, key invalidation, process death, backup/restore, upgrade/migration aur storage failure recovery complete karo.
- [ ] **Phase 24 — TLS/pinning:** Real HTTPS origin aur independently controlled primary/backup SPKI pins verify karo; wrong host/pin, proxy, redirects, outage, rotation aur emergency recovery device par test karo.
- [ ] **Phase 25 — Native scaffold:** NDK/CMake, supported ABIs, JNI loading, R8 packaging aur emulator/real-device behavior test karo; native strings ko secret ya security proof na maano.
- [ ] **Phase 26 — Native integrity signals:** Real-device availability aur false positives/negatives review karo; ye mutable client heuristics hain, attestation nahi.
- [ ] **Phase 27 — Local integrity guard:** Controlled signer/DEX metadata, split APK policy, release build aur lockout behavior device par verify karo; independent trustworthy attestation/authorization design abhi pending hai.
- [ ] **Phase 28 — Backend integrity metadata:** Concurrent release reads ki sibling cancellation ka fake test add hai; Android reporting integration, actual signed release metadata, nonce races/failover aur independent attestation policy verify karo. Self-reported metadata se access grant nahi hona chahiye.
- [ ] **Phase 29 — Tamper response:** MongoDB TTL/index, spoofed-report abuse, privacy/retention, throttling aur Brevo owner alert ki live verification aur review karo.
- [ ] **Phase 30 — Invalid-app screen:** Real official URL, signed release, accessibility, recovery, process restart aur OEM/device UX test karo; local lockout tamper-proof nahi hai.
- [ ] **Phase 31 — App shell/auth UI:** Read-only user account details endpoint aur explicit Android profile screen source add hain; malformed Unicode backend/host presentation checks mein reject hota hai; profile editing abhi disabled hai. Safe editing ke liye durable monotonic revision/CAS (ABA aur ambiguous completion/retry samet), strict collation, supported driver timeout semantics aur migration/design review ke baad real replica concurrency/failover tests karo. Live auth/DB, Android lifecycle/privacy/accessibility aur role checks device par verify karo. Full navigation/back-stack, localization/accessibility, real TLS/auth/mail end-to-end, session recovery aur process/rotation behavior test aur complete karo.
- [ ] **Phase 32 — Session interceptor:** Real network/session revocation, malformed responses, concurrent calls, invalid-app reporting, lifecycle aur server-side authorization integration test karo.

### 33–50: Permissions, overlay aur stop controls

- [ ] **Phase 33 — Permission dashboard:** OS version/OEM par status refresh, individual notification channels, explanations, accessibility aur Settings return behavior verify karo.
- [ ] **Phase 34 — Microphone/notifications:** Explicit consent, denial/permanent denial, Android version differences, notification permissions aur foreground service requirements real device par test karo.
- [ ] **Phase 35 — Overlay permission:** Grant/deny/revoke, Settings fallback, activity resume, OEM behavior aur security/accessibility effects verify karo.
- [ ] **Phase 36 — Accessibility:** Setup-only service ki binding/disclosure test karo; real window retrieval/actions tabhi implement/enable karo jab scoped consent, privacy, platform policy aur independent security/device review complete ho.
- [ ] **Phase 37 — Notification listener:** One-time package-scoped OTP task ka real listener/lifecycle/revoke test, package/sender ambiguity aur sensitive-memory/privacy review karo; automatic agent access/submit abhi nahi hai.
- [ ] **Phase 38 — Screen projection:** Android 14/15 consent, foreground lifecycle, resize, pause/stop, teardown aur overlay interaction test karo. Current projection no-frame hai; future capture ke liye explicit privacy/secure-window design chahiye.
- [ ] **Phase 39 — Foreground/OEM:** Foreground-service restrictions, channels, app background/process kill, optional battery settings aur vendor-specific behavior validate karo; automatic exemption assume na karo.
- [ ] **Phase 40 — Optional permissions:** Contacts/calls/camera/media/calendar/SMS fallback jaise future features ke liye contextual request, least privilege, denial fallback, revocation aur policy review implement karo; abhi features present nahi hain.
- [ ] **Phase 41 — Overlay service:** Real WindowManager/Compose lifecycle, close/timeout, rotation, permission revoke, task removal aur background reliability test karo.
- [ ] **Phase 42 — Edge handle:** Touch/accessibility target, drag/snap, gestures aur OEM behavior test karo; actual wake/task connection pending hai.
- [ ] **Phase 43 — Edge tuck:** Insets, foldables, gesture conflicts, portrait/landscape persistence, rotation aur device accessibility verify karo.
- [ ] **Phase 44 — Glow border:** Real voice-state integration, touch-through/obscuring behavior, compositor/capture safety aur OEM tests pending hain; preview passthrough guarantee nahi hai.
- [ ] **Phase 45 — Avatar states:** Actual voice/task/OTP/confirmation state wiring, accessibility/localization aur real device rendering complete/test karo.
- [ ] **Phase 46 — Status pill:** Real status feed, Hindi/English/Hinglish translations, TalkBack/live-region behavior aur device UX verify karo.
- [ ] **Phase 47 — Quick chat:** Actual transcript/reply transport, recognition/assistant state, privacy, stop behavior aur device UI implement/test karo; existing UI preview hai.
- [ ] **Phase 48 — Capture/action safety:** Real protected actions/screenshot integration, overlay hide barrier, secure-window/occlusion aur compositor/touch behavior independent device review se verify karo.
- [ ] **Phase 49 — Sounds/haptics:** Actual task/wake events se feedback connect karo; opt-in settings, DND, ringer, volume aur accessibility behavior real devices par test karo.
- [ ] **Phase 50 — Emergency stop:** Real wake/voice/automation/network jobs ko cancellation registry se integrate karo; races, in-flight actions aur reliable user-visible stop verify karo. Shake/global shortcut abhi implemented nahi; OS restrictions review karo.

### 51–60: Wake word, audio aur local commands

- [ ] **Phase 51 — Wake service:** Continuous opt-in wake service design/implement karo; microphone foreground lifecycle, permission/privacy, interruption, battery aur device behavior validate karo. Current service sirf explicit short self-test hai.
- [ ] **Phase 52 — Wake model:** Hey/Hye/Hi/Hai/Aye Firangi coverage wala suitable offline keyword model choose/train/integrate karo; library + model/data licensing, accuracy, false wakes aur resource use verify karo.
- [ ] **Phase 53 — Wake settings:** Sensitivity/variant/debounce/cooldown ko real detector se connect karo; secure preference migration, user controls aur device settings behavior test karo.
- [ ] **Phase 54 — Audio interruption:** Calls, other recordings, mic mute, audio focus, background restrictions aur pause/resume policy implement aur OEM/devices par verify karo.
- [ ] **Phase 55 — VAD:** Current sound-energy heuristic ko speech detection na samjho; real VAD/endpointing choose, integrate, calibrate aur noisy/quiet real-audio tests karo.
- [ ] **Phase 56 — Recognition:** Supported Hindi/English/Hinglish models, on-device availability, provider data/network privacy, accuracy, timeout/cancellation aur transcript-to-command safety validate karo; optional backend fallback abhi nahi hai.
- [ ] **Phase 57 — TTS:** General response playback, Hindi/English voice selection, Indian number/₹/math formatting, provider privacy/offline behavior aur device tests complete karo.
- [ ] **Phase 58 — Barge-in:** Spoken Stop/Ruko/wake interruption, audio focus handoff, reliable stop aur safe microphone reopen implement/test karo; abhi manual cancellation hi hai.
- [ ] **Phase 59 — Wake bridge:** Real wake event ko avatar, optional chime, recognition aur task lifecycle se connect karo; false triggers, consent, screen state aur emergency stop test karo.
- [ ] **Phase 60 — Offline commands:** Voice-driven safe commands, supported flashlight/app/timer/settings actions, explicit confirmation, permission fallback, localization aur actual OS behavior complete/test karo. Existing grammar limited typed preview hai; explicit confirmation aur stop-epoch ke saath 1–60 minute timer intents ka source + fake/host checks add hain, lekin OS/clock app/device behavior unverified hai.

### 61–70: Gemini, context, vision efficiency aur usage

- [ ] **Phase 61 — Gemini gateway:** Current model availability/API behavior, server credentials, provider privacy, live staging calls, timeouts/errors aur budget verify karo; gateway abhi production routes se disconnected hai.
- [ ] **Phase 62 — API key pool:** Cross-worker/distributed coordination, durable cooldown, provider-project quotas, rotation/recovery aur concurrency/failover controls design/test karo; process-local prototype par production quota depend na karo.
- [ ] **Phase 63 — Prompts:** Language/identity, untrusted input separation, task context, prompt-injection and sensitive-data controls evaluate karo; prompts ko authorization ya safety guarantee na maano.
- [ ] **Phase 64 — Action schema:** Proposals ke liye server/client validation, allowlists, grounding, authorization, freshness aur explicit confirmations integrate karo; schema alone action permission nahi hai.
- [ ] **Phase 65 — Agent endpoints:** Current `/agent/chat` aur `/agent/step` guarded 503 hain. Trusted session/consent, independent security policy, atomic quota/cost reservation, input validation aur safe execution ready/test hone ke baad hi enable karo.
- [ ] **Phase 66 — Context:** Disconnected process-local prototype ke tasks original token/session expiry ya 15-minute TTL par expire hote hain, cleanup lazy hai; mocked clock/expiry tests add hain. Real consent/session lifecycle, logout/revocation/stop cleanup, worker boundaries, retention/privacy aur prompt integration implement/test karo; process-local lazy-expiry prototype ko durable history na samjho.
- [ ] **Phase 67 — Images:** Actual consented capture/upload, server-enforced plan limits, secure crop/redaction, Android bitmap/JPEG codec, native memory aur device behavior test karo. No real screenshot pipeline abhi connected hai.
- [ ] **Phase 68 — Math/study:** Experimental authenticated calculator endpoint aur manual Android screen source add hain; signed/zero-coefficient linear cases, rounding indication aur exact-rational EMI half-paise fix + reference tests add hue. Android form financial/percentage bounds aur strict bounded response presentation source + Kotlin host checks add hain (Android build/device tests nahi). Android build/device/session/privacy verify karo, agent/TTS integration safely complete karo, supported operations, Hindi/English explanations, unsupported/general questions aur GST/EMI accuracy/disclaimers independently validate karo.
- [ ] **Phase 69 — Recovery:** Fresh screen observation, safe user handoff, bounded retries, task state aur stop integration implement/test karo; advice-only prototype UI actions nahi karta.
- [ ] **Phase 70 — Usage/cost:** Actual provider usage capture, unknown-usage handling, pricing/version/currency, MongoDB live write/TTL/failover, idempotency aur cost reconciliation test karo. Existing usage events quota/billing enforcement nahi hain.

### 71–80: Grounding, actions, verification aur privacy

- [ ] **Phase 71 — UI tree:** Real accessibility traversal ke liye bounded collection, sensitive-label suppression, app/window scope, privacy/consent, stale-node handling aur Android device tests implement karo; existing JSON synthetic hai.
- [ ] **Phase 72 — Grounding:** Real accessibility + vision coordinates ko window/inset/rotation/occlusion/ambiguity ke saath reconcile karo; user intent aur target authorization independently verify karo.
- [ ] **Phase 73 — Action execution:** Gestures/scroll/navigation/settle delays aur post-action verification implement karo; action-time freshness, allowed packages, race handling aur stop/cancel safety bina prove kiye executor enable na karo.
- [ ] **Phase 74 — Text/apps:** Unicode input, policy-safe fallback, explicit user-selected app matching, PackageManager visibility, package verification aur no-secret logging implement/test karo; preview suggestions launch nahi karti.
- [ ] **Phase 75 — Human verification:** User ko CAPTCHA original app/site par khud complete karne ya accessible alternative use karne do; current state sirf manual handoff hai. Future behavior mein explicit consent aur service rules follow karo; automatic processing abhi nahi hai.
- [ ] **Phase 76 — OTP task:** One-time listener ka package/sender identity limitation, notification permission scope, code retention, lifecycle/expiry/revocation aur user verification real device par validate karo; screen-active timer se approximately 60-second clearing aur stale-timer guard source/host checks mein add hain, device par unverified; agent auto-fill abhi absent hai.
- [ ] **Phase 77 — Recovery/sharing:** Browser/form error handling aur user-controlled download/share flow implement karo; URI scope, recipient confirmation, file privacy, permissions aur no-blind-retry tests add karo.
- [ ] **Phase 78 — Task state:** Observe → Think → Act → Verify ko real task/session, step caps, general loop detection, status, error/abort, lifecycle aur emergency stop se securely integrate karo.
- [ ] **Phase 79 — Risk guard:** Payment, call, delete, ID aur ambiguous recipient ke liye exact action/recipient-bound user confirmation enforce karo; expiry/replay/race, masked/full ID choice aur PDF password reminder UX test karo.
- [ ] **Phase 80 — Documents/privacy:** Camera math, PDF reader/translator, user-controlled history, retention/deletion, actual sensitive-data redaction aur privacy controls implement/test karo; current screen reminders only hain.

### 81–90: Quotas, UPI billing aur owner dashboard

- [ ] **Phase 81 — Quotas:** Server-side monthly task/model-token/step caps, trusted owner policy, atomic reservations, concurrency, unknown provider usage, overrun/reconciliation aur exhausted-plan response implement/test karo.
- [ ] **Phase 82 — Activation codes:** Secure high-entropy code issuance, verified-email/order binding, expiry, hashed storage, key rotation, rate limits aur atomic single-use consume implement karo; current token comparison stateless hai.
- [ ] **Phase 83 — UPI orders:** Authenticated server-backed plan listing, price snapshot, QR/UTR submission, duplicate/fraud controls, independent payment reconciliation aur owner alert implement/test karo; UTR alone payment proof nahi.
- [ ] **Phase 84 — Approval:** Fresh owner authentication/authorization, idempotent transactional approve/reject, code generation, durable outbox, invoice/code delivery aur failure/recovery test karo.
- [ ] **Phase 85 — Redemption:** Verified eligible buyer, exact approved order/unused unexpired code, atomic one-time consume, account activation/extension, order update, concurrency/failover aur confirmation implement/test karo.
- [ ] **Phase 86 — Plans UI:** Real server catalog, account quota/expiry, UPI/UTR, redemption, purchase history, loading/errors aur accessibility implement karo. ₹20/₹40/₹60 current cards **not-for-sale examples** hain.
- [ ] **Phase 87 — Expiry:** Synchronous entitlement enforcement, renewal/rollover policy, scheduler, deduplicated reminders, durable email, concurrency aur expiry-boundary tests implement karo.
- [ ] **Phase 88 — Owner UI:** Existing Settings → owner sign-in ko real Android/backend/Brevo par validate karo; secure owner session/logout, recovery aur admin navigation complete karo.
- [ ] **Phase 89 — Purchase ledger:** Authorized paginated/filterable buyer/order/UTR/status/date/code ledger, approval queue, reconciled revenue/refund/tax/fees, actual AI cost aur clearly defined net metrics implement/test karo. Current numbers synthetic hain.
- [ ] **Phase 90 — Owner controls:** Authorized session management/bans, plan gifts/extensions, pricing/quotas, model/key management, tamper logs, announcements, maintenance, CSV aur optional web panel implement karo; step-up review, audit logs, secret custody aur race-safe mutations add karo.

### 91–100: Update, testing, legal, CI aur launch

- [ ] **Phase 91 — OTA:** Trusted release metadata/repository, bounded secure download, final APK signer/package/version/hash verification, file-replacement protection, anti-rollback aur explicit installation consent implement/test karo; current local digest comparison installer nahi hai.
- [ ] **Phase 92 — Performance:** Actual devices par idle/foreground memory, CPU, battery, thermal, bitmap/codec aur projection lifecycle profile karo; future wake/ImageReader implementation ka cleanup aur resource budgets separately test karo.
- [ ] **Phase 93 — OEM:** Samsung, Xiaomi/Redmi/POCO/HyperOS, Oppo/Realme aur Vivo ke representative OS builds par permissions, listener, overlay, projection, screen-off, process death, stop aur battery restrictions test karo; matrix abhi unexecuted hai.
- [ ] **Phase 94 — Security audit:** Full content/history/artifact secret scan, dependency review, release signing, pin rotation, official URL, session races, privacy, abuse/fraud aur independent security review complete karo. Client checks ko attestation na samjho.
- [ ] **Phase 95 — Backend tests:** Disposable single-node replica CI job configured but unexecuted; hosted result verify karo. Real replica-set/Brevo/provider integration, auth/transfer/integrity races, approval/redemption, quotas, owner bypass, billing failover aur Gemini failures ka coverage implement/run karo; unimplemented workflows ko passed mark na karo.
- [ ] **Phase 96 — Android tests:** Official Gradle/JUnit/instrumentation + real-device tests for wake variants/debounce, signer/integrity, sessions/TLS, OTP, tree bounds, action confirmation, task loops, stop/privacy aur lifecycle complete karo; existing host/shim tests Android runtime nahi hain.
- [ ] **Phase 97 — Legal:** Operator/contact, jurisdictions/age rules, accessibility disclosure, privacy notice, terms, actual vendors/data flows, consent, rights, retention/deletion, support/refunds aur incident process counsel se review/approve karao; current legal text draft hai.
- [ ] **Phase 98 — CI/release:** Offline aur disposable single-node MongoDB integration CI jobs configured but not hosted-run; GitHub par run/inspect karo aur Mongo image digest verify/pin karo; Android test/build/sign/publish pipeline, restricted signing custody/approvals, pinned toolchain/dependencies, provenance, final APK/certificate/DEX hashes aur rollback establish karo. Signed-release workflow abhi scaffold hai.
- [ ] **Phase 99 — Deployment:** Hosting/MongoDB Atlas ya suitable equivalent, replica-set/network permissions, verified Brevo sender, provider terms/actual quotas/cost, monitoring/alerts, secure secrets, encrypted backups aur isolated restore/failover drills complete karo. Abhi kuch deploy ya live verify nahi hua.
- [ ] **Phase 100 — Launch rehearsal:** Sab prerequisites ke baad staging/synthetic accounts aur payment sandbox mein install → signup/OTP → session lock/transfer → wake/assistant → UPI order → owner approval → code delivery/redemption → ledger/support test karo; failures, evidence, retest aur legal/security/engineering sign-offs record karo. Rehearsal abhi blocked/not executed hai.

### Shared blockers aur operator decisions — bhi pending

- [ ] **Consent/privacy:** Har sensitive capability ke liye clear in-app disclosure, scoped opt-in, revoke/stop, minimal data collection, secure-window behavior, retention/deletion aur independent privacy/accessibility review complete karo.
- [ ] **Trust boundaries:** Account roles, user actions, payment verification aur quotas ka final decision trusted server par rakho; client flags, synthetic reviews, reported hashes aur example calculations ko proof na maano.
- [ ] **Operational setup:** Operator/support/legal contacts, supported countries/languages/devices, hosting and data regions, real AI budgets, email sender/domain, payment reconciliation, backups aur incident/restore owners choose karo; current provider limits aur costs independently verify karo.
- [ ] **Release/security:** Signing-key custody/rotation, official distribution URL, verified certificate/SPKI pins, artifact provenance, secret scanning, dependency/SBOM policy, monitoring, security incident/rollback aur abuse response establish karo. Credentials/private keys chat ya repository mein share na karo.
- [ ] **Acceptance:** Har implementation ke liye real tests/evidence aur responsible reviewer record karo; pending/live-skipped ko complete mark na karo. No full Android build, live DB/provider, paid flow, signed release ya launch rehearsal abhi verified hai.

**Previous verification history:** 493 backend tests passed, 15 skipped; 26 source checks passed; selected Kotlin host/fake checks passed. Latest results upar diye gaye hain; ye live integration, Android-device test ya launch approval nahi.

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
| Phase 09: rate limiting | ⏳ Implementation aur mocked tests complete; live MongoDB aur route integration pending | MongoDB sliding-window limiter multiple auth/integrity/agent routes par integrated; future routes aur live tests pending. |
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
| Phase 20: session cleanup and owner guard | ⏳ Implementation aur mocked tests complete; live MongoDB verification pending | Idle expiry, bounded cleanup, owner session guard and current-session logout; future protected routes aur live races pending. |
| Phase 21: Android scaffold | ⏳ Source complete; build/device pending | Compose/Hilt, Gradle Kotlin DSL, SDK 26–35 aur dev/prod variants; official Android SDK/build aur device unavailable, local host JDK/Kotlin only. |
| Phase 22: branding and release | ⏳ Source complete; release/device pending | English/Hindi, backup/cleartext rules, R8 aur shrink settings; merged APK unverified. |
| Phase 23: secure storage | ⏳ Source/tests added; device pending | Keystore-backed encrypted preferences; real device/invalidation/auth integration pending. |
| Phase 24: network security | ⏳ Source complete; real pins/TLS pending | HTTPS-only pinned client and rotation guide; no production endpoint/pins configured. |
| Phase 25: native scaffold | ⏳ Source and host C++ check complete; NDK/device pending | Public JNI configuration only; no integrity claims. |
| Phase 26: native signals | ⏳ Source/host checks; Android device pending | Signer comparison, tracing/marker heuristics; no attestation. |
| Phase 27: Android integrity guard | ⏳ Source complete; build/device pending | Package/signer/debugger/DEX checks; real release metadata pending. |
| Phase 28: backend integrity check | ⏳ Mocked tests complete; live/attestation pending | Single-use session-bound nonce aur untrusted release metadata comparison; no privilege grant. |
| Phase 29: tamper response | ⏳ Mocked tests complete; live delivery/privacy pending | Pseudonymous rejection events aur best-effort throttled owner alert. |
| Phase 30: invalid APK screen | ⏳ Source complete; device/backend integration pending | Local lockout screen aur configured release URL; not tamper-proof. |
| Phase 31: app shell | ⏳ Experimental source; Android/end-to-end pending | Auth flows, role-specific home and read-only profile endpoint/UI source; live DB/device validation pending. |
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
| Phase 66: context | ⏳ Isolated process-memory primitive | Bounded session-scoped history; no route, prompt or revocation integration. |
| Phase 67: image efficiency | ⏳ Android source only | Crop/resize/JPEG presets; no capture, plan enforcement or device validation. |
| Phase 68: math and study | ⏳ Experimental endpoint and Android source | Signed/degenerate linear cases, approximation indicator and exact-rational EMI tie fix; reference/fake-HTTP/form checks pass; Android build/device, live auth, agent/TTS and professional financial/language validation pending. |
| Phase 69: planner recovery | ⏳ Advice only | Bounded state machine; no UI action or real observation. |
| Phase 70: usage accounting | ⏳ Disconnected prototype | Optional cost metadata, Mongo indexes and fake tests; not quota/billing. |
| Phase 71: UI tree | ⏳ Synthetic only | Bounded/redacted synthetic JSON; accessibility service remains setup-only. |
| Phase 72: grounding | ⏳ Synthetic geometry only | Ambiguity-aware lookup; no vision frames or real node access. |
| Phase 73: action executor | ⏳ Review only | Descriptions and settle suggestions; executor cannot dispatch gestures. |
| Phase 74: text/app match | ⏳ Preview logic only | Unicode and synthetic fuzzy suggestions; no typing/app launch. |
| Phase 75: CAPTCHA helper | ⏳ Manual handoff only | User completes challenge in original app/site; no OCR or automatic fill. |
| Phase 76: OTP extraction | ⏳ Experimental Android source | One-time scoped listener and approximate UI timeout/stale-timer guard host-tested with simulated flow/clock; no device verification. |
| Phase 77: recovery/sharing | ⏳ Advice only | No browser/form action, file download or share flow. |
| Phase 78: task state | ⏳ Disconnected simulation | Step cap, unchanged stop and abort; no action or actual verification. |
| Phase 79: risk guard | ⏳ Advice only | Caller-supplied labels; no enforced confirmation or ID selection. |
| Phase 80: documents/privacy | ⏳ Static reminders | No document processing, history or comprehensive redaction. |
| Phase 81: quotas | ⏳ Estimate only | No reservations, owner bypass or enforcement. |
| Phase 82: activation codes | ⏳ Binding experiment only | Stateless token matching is not single use or issued to users. |
| Phase 83: UPI orders | ⏳ Toy status diagram | No payment, UTR, QR, plan listing or alerts. |
| Phase 84: approval | ⏳ Toy status diagram | No authenticated approval, real code creation or invoice. |
| Phase 85: redemption | ⏳ Toy status diagram | No account verification, atomic redemption or entitlement changes. |
| Phase 86: plans UI | ⏳ Static examples only | Not for sale; no UPI, redemption, account state or history. |
| Phase 87: expiry | ⏳ Comparison only | No scheduler, entitlement changes or reminder delivery. |
| Phase 88: owner login UI | ⏳ Experimental source | Settings links to existing sign-in; real Android/backend validation pending. |
| Phase 89: purchase ledger | ⏳ Synthetic arithmetic | No real records, verified financial metrics or approval queue. |
| Phase 90: owner controls | ⏳ Unavailable | No management endpoints, exports or live web panel. |
| Phase 91: OTA | ⏳ Offline digest comparison only | No authenticated metadata, downloader, signing validation or install. |
| Phase 92: performance | ⏳ Test plan and host fakes | No device memory, battery, wake or capture profiling. |
| Phase 93: OEM compatibility | ⏳ Unexecuted matrix | No Samsung/Xiaomi/Oppo/Realme/Vivo devices tested. |
| Phase 94: security self-audit | ⏳ Limited source review | Release blockers documented; no comprehensive scan or independent review. |
| Phase 95: backend tests | ⏳ Partial fake/local tests | Billing/quotas missing; live replica-set/provider tests pending. |
| Phase 96: Android tests | ⏳ Host/JUnit-source only | No official Gradle build, device or instrumentation run. |
| Phase 97: legal | ⏳ Draft only | Operator/counsel review and actual legal processes pending. |
| Phase 98: CI/release | ⏳ Backend CI configured | No GitHub run; Android signed-release workflow remains scaffold. |
| Phase 99: deployment | ⏳ Planning only | No live hosting, Atlas backup, Brevo setup or cost verification. |
| Phase 100: rehearsal | ⏳ Blocked/not executed | Critical features, release and operations remain incomplete. |

**Important:** Signup initiation, experimental verification/first session, password login, OTP session transfer, current-session logout, experimental OTP password reset aur owner login implemented hain, lekin live MongoDB replica-set/nonce/seed/limiter/health aur real Brevo delivery verification pending hai. Standalone Compose verification/resend/transfer/reset/owner 2FA transactions support nahi karta. Active-session dependency `/auth/session` aur `/auth/logout` par integrated hai; future protected routes, live owner logout verification aur lost-response recovery pending hain; billing routes absent hain aur agent routes fail-closed 503 hain; seeded flags aur quotas enforce nahi hote. Android mein experimental shell/security scaffolds hain; owner panel aur release pipeline largely placeholders hain. Real accounts/payments/secrets ke liye use na karein.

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
- [ ] ⏳ Pre-auth edge limits, session recovery, live owner logout verification aur deployment privacy/security audit pending.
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
- [ ] ⏳ Experimental owner logout source added; live authorization/revocation verification pending.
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
- [ ] ⏳ Future owner/business routes ko guarded router, route-specific authorization aur atomic write checks dena; owner logout live verification pending.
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

## Phases 66–70 — Isolated resource primitives

- [x] ✅ Bounded session-scoped memory, conservative recovery advice and explicit wait/stop behavior; no agent/task integration.
- [x] ✅ Android bitmap crop/resize, capped JPEG output source and local presets; synthetic host/fake tests and compile-only check.
- [x] ✅ Bounded Decimal arithmetic, simple linear/percentage/GST/EMI helpers with limited steps and English/Hindi text.
- [x] ✅ Optional usage-event model/store, explicit price estimates, majority/idempotent-write checks and new Mongo TTL/user indexes; fake DB tests only.
- [ ] ⏳ No real screenshot frames, plan enforcement, app math/TTS, actual planner recovery, provider usage capture, quota reservation, reconciliation or billing.
- [ ] ⏳ Session revocation/consent lifecycle, live MongoDB/index/TTL/failover, provider/token/cost validation, Android build/device/codec testing and privacy review pending. See `docs/AGENT_RESOURCE_PRIMITIVES.md`.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **438 passed, 15 skipped, 9 warnings**; fake-only storage, no live DB or provider.
- ✅ `python3 -m unittest discover -s tests -q` — **19 passed**, source/XML/host checks only.
- ✅ Image geometry, capped-buffer and fake-bitmap Kotlin host checks passed; Android bitmap sources type-checked against third-party API 35 jar (no device/codec execution).
- ✅ `pip check` and `git diff --check` passed; instrumentation test source added but not executed.

## Phases 71–75 — Synthetic automation previews

- [x] ✅ Bounded synthetic tree JSON with explicit sensitivity redaction, Unicode validation and inherited redaction; no live accessibility nodes.
- [x] ✅ Synthetic coordinate grounding with ambiguity checks, bounded action reviews and proposed settle durations; executor always rejects execution.
- [x] ✅ Bounded Unicode/fuzzy app suggestions and manual human-verification handoff; no PackageManager lookup, typing, OCR or automatic challenge submission.
- [x] ✅ Kotlin host tests on synthetic data and source/XML checks confirming accessibility remains setup-only.
- [ ] ⏳ Live tree collection/vision, consent/privacy/grounding, actual gestures/scrolling/navigation, keyboard fallback, app selection, CAPTCHA crop/vision and user-facing automation remain incomplete.
- [ ] ⏳ Official Android build, device/OEM testing, genuine secure-window/overlay and accessibility/privacy/security review pending. See `docs/AUTOMATION_PREVIEW.md`.

### Verification results

- ✅ `android-app/tools/run_automation_preview_host_checks.sh` — synthetic JSON/grounding/action/app-match/manual-handoff tests only.
- ✅ `python3 -m unittest discover -s tests -q` — **20 passed**; source/XML/host checks only.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **438 passed, 15 skipped, 9 warnings**; no live DB or provider.
- ⏳ No official Android Gradle build, instrumentation, real accessibility nodes, gestures, CAPTCHA processing or device execution.

## Phases 76–80 — Task safety previews

- [x] ✅ Existing explicit one-time OTP task: extracted local heuristic for synthetic host testing and redacted `Found.toString()`; no new notification capability.
- [x] ✅ Disconnected enum-only task simulation with bounded steps, consecutive unchanged stop, status, abort and concurrency tests; no real action or verification.
- [x] ✅ Static recovery and risk advice; informational document sharing/password reminders on tools screen.
- [ ] ⏳ Real file sharing, enforced risk confirmations, live task execution and verification, document workflows, task history and comprehensive redaction remain absent. No masking selector or PDF handling.
- [ ] ⏳ Actual notification listener, Compose UI, Android build and device lifecycle/security tests remain pending. See `docs/TASK_SAFETY_PREVIEWS.md`.

### Verification results

- ✅ `android-app/tools/run_otp_extraction_host_checks.sh` — fabricated OTP text, pure Kotlin regex only.
- ✅ `python3 -m unittest discover -s tests -q` — **21 passed**; source/XML/host checks.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **451 passed, 15 skipped, 9 warnings**; no live database/provider.
- ⏳ No official Android build, emulator/device, real notification or sharing tests.

## Phases 81–85 — Billing previews only

- [x] ✅ Disconnected bounded quota estimate; unknown usage/period returns unavailable, not an authorization or reservation.
- [x] ✅ Synthetic random-token/keyed-digest binding to canonical email and order UUID; stateless match deliberately does not provide single use.
- [x] ✅ Pure toy order status transitions with invalid/terminal cases rejected; no customer data, persistence or routes.
- [x] ✅ Tests cover quota boundaries, token binding, toy transitions and absence of billing routes. See `docs/BILLING_PREVIEWS.md`.
- [ ] ⏳ Live quota enforcement/owner bypass, UPI/UTR/QR and payment verification, authenticated approval, single-use email-locked issuance/redemption, entitlement updates and Brevo delivery remain unimplemented.
- [ ] ⏳ Live replica-set transactions/concurrency/failover, delivery reconciliation, security/fraud/privacy review, Android UI and legal/compliance decisions required before real payments.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **462 passed, 15 skipped, 9 warnings**; isolated/fake tests, no live database, payment provider or mail.
- ✅ `python3 -m unittest discover -s tests -q` — **21 passed**; source/XML/host checks.
- ⏳ No real billing, UPI verification, plan activation, quota enforcement, official Android build or device test.

## Phases 86–90 — Plan and owner previews

- [x] ✅ Explicitly non-purchasable static plan examples and Settings entry to existing owner sign-in; controls marked unavailable.
- [x] ✅ Disconnected UTC expiry comparison; no database, scheduler, notification or entitlement update.
- [x] ✅ Synthetic-only status/amount filtering and arithmetic with unknown cost retained; no real ledger or financial claim.
- [x] ✅ Source/host and synthetic backend tests, including no additional owner routes. See `docs/PLANS_OWNER_PREVIEWS.md`.
- [ ] ⏳ Real server-backed plan UI, UPI/UTR, redemption, expiry enforcement/reminders, verified ledger and owner management remain unimplemented.
- [ ] ⏳ Official Android build, UI/device testing, MongoDB replica-set concurrency/failover, real mail/payment and security/privacy/compliance review remain pending.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **482 passed, 15 skipped, 9 warnings**; no live database, payment provider or mail.
- ✅ `python3 -m unittest discover -s tests -q` — **22 passed**; source/XML/host checks.
- ✅ `android-app/tools/run_plan_preview_host_checks.sh` — static example data only; no Compose runtime.
- ⏳ No official Android build, emulator/device, actual billing, real ledger, scheduler or owner mutation test.

## Latest batch — logout driver fix and mail outcome safety

- **Phase 17 / owner logout:** Installed Motor `update_one` unsupported `maxTimeMS` keyword ki wajah se previous owner logout real driver par fail ho sakta tha. Argument remove kiya; deadline client-side only hai, aur timed-out write server par complete ho sakti hai. Strict fake aur installed-Motor-signature regression add kiya.
- Actual Motor driver ko local scripted MongoDB-wire server se test kiya for owner/user logout and session guards: update/find/touch commands, predicates, read/write concerns, success/revoked/error aur owner timeout behavior. Ye **simulated wire responses** hain; no database query execution, actual replica-set, failover ya real revocation verify nahi hui. Dev-only `mockupdb` pinned dependency add hua. Static AST signature check 50+ calls inspect karta hai but `**kwargs`, runtime data aur server support prove nahi karta.
- **Phase 05 / mail:** Unexpected SMTP or queue errors ka outcome ab `unknown` hai, confirmed failure nahi; automatic retry nahi hota. Known SMTP rejections/unsupported STARTTLS ka existing safe handling retained. Mock tests only; no Brevo delivery or durable outbox.
- Full backend suite **722 passed, 17 skipped, 9 warnings**; source checks **31 passed**, `pip check`, compileall aur `git diff --check` passed. Local-command and calculator Kotlin host/fake checks passed; no Android build/device test.
- Phase 05/16/17/19/95 ki progress partial hai. Real MongoDB replica/Brevo/device, security review aur other listed dependencies pending hone se consolidated entries ko complete mark nahi kiya.

## Latest batch — backend cleanup and cancellation safety

- Health endpoint ke concurrent Mongo reads aur integrity metadata ke concurrent release reads ab task groups use karte hain: ek read fail ho ya caller cancel kare to sibling task cancel karke await hoti hai. Fake tests failure, parent cancellation, generic 503/redaction aur consumed-nonce handling cover karte hain. Driver cancellation server-side operation stop hone ki guarantee nahi hai; integrity metadata ab bhi attestation nahi hai.
- Lifespan shutdown initialized services ko original order mein close karne ki koshish karta hai, even if an earlier close fails; cancellation cleanup attempts ke baad propagate hoti hai aur close error generic hai. Fake tests partial startup, failures, cancellation, state clearing aur Mongo-client close cover karte hain. Hung services, repeated cancellation, process kill aur uncertain SMTP/database completion ki guarantee nahi; mail queue durable nahi hai.
- Full backend **697 passed, 17 skipped, 9 warnings**; repository source checks **31 passed**, `pip check`, compileall aur `git diff --check` passed. Timer host/fake checks aur non-Compose voice compile-only check third-party Android API jar se passed; ye official build/device testing nahi.
- Requested 30 consolidated entries poori nahi hui: changes phases 02, 10 aur 28 ki partial progress hain. Live replica, Docker/Android/device, provider, production security aur independent reviews pending hain; **105 consolidated entries abhi unchecked hain**.

## Latest batch — bounded typed timers and wider local checks

- Phase 60 partial: exact typed `timer 1 minute` through `timer 60 minutes` and reverse-order forms now create an immutable, duration-bound proposal. The user must review and confirm, foreground and stop-epoch checks still apply, and an Android clock intent requests the same duration with `EXTRA_SKIP_UI=false`. A third-party clock app may still start the timer immediately; there is no speech-to-command bridge or automatic action. Hindi/Hinglish one-minute aliases remain supported; broad free-form timer/alarm parsing is not implemented.
- Typed command input, status and pending proposal clear on activity pause/disposal; keyboard/OS/JVM copies cannot be securely erased. Kotlin host tests exercise all integer durations and invalid syntax; fake Android tests check intent extras, selected settings, battery and errors. Non-Compose voice classes type-checked using a **third-party** API 35 jar (`Sable/android-platforms`, Git blob `2d6652edf0fb6046a23638f3a2f2c6246c745b08`); this is not the official Android SDK or an Android runtime test.
- Ran synthetic/host checks for automation previews, OTP, overlay, plans, profile, stop, update digest, voice, math form/result and fake recognition; bitmap buffer/geometry/fake tests and non-Compose bitmap/overlay compile-only checks also passed against that jar where required. No real permission, clock app, speech provider, Android UI, codec or device behavior was exercised.
- Backend **687 passed, 17 skipped, 9 warnings**, source **31 passed**, `pip check`, compileall and `git diff --check` passed. Docker/mongod and official Android SDK/NDK/Gradle/device were unavailable; replica, provider, deployment and independent review remain pending. The requested 20 complete phase/blocker entries were **not** achieved; all 105 consolidated entries remain pending rather than marking partial work complete.

## Latest batch — calculator form and response safety

- Android calculator form now rejects zero percentage denominators, zero EMI principal, out-of-range financial amounts/rates and unsupported amount precision before sending. The backend remains authoritative and may reject additional cases; the financial/tax advice disclaimer remains.
- Android result presentation now requires a bounded string answer, 1–10 bounded string steps and an explicit Boolean approximation flag. Invalid/control/surrogate response text is not displayed; tabs in calculation steps are displayed as spaces. This checks format only—not transport authenticity or mathematical correctness—and older servers without the Boolean flag are incompatible.
- Added Kotlin host form/result checks and 10 matching backend HTTP boundary cases. Full backend suite **687 passed, 17 skipped, 9 warnings**; source checks **31 passed**; math form, math result, profile and OTP Kotlin host checks, `pip check`, compileall and `git diff --check` passed.
- No official Android build, Compose/lifecycle/network/device test, live MongoDB/limiter, localization review or independent financial review was performed. Phase 68 and the other consolidated entries remain pending.

## Latest batch — 10 focused safeguards (phases remain pending)

User-requested batch mein neeche 10 **chhote safeguards/checks** implement aur locally test kiye; ye 105 consolidated phase/blocker entries mein se 10 poori entries complete hone ka claim nahi hain:

1. Covered JSON routes par duplicate `Content-Type` reject.
2. Duplicate `Transfer-Encoding` reject.
3. Comma-separated/repeated transfer-coding values reject.
4. Unsupported/empty transfer encoding reject; single `chunked` accepted.
5. JSON `NaN` reject.
6. JSON `Infinity` reject.
7. JSON `-Infinity` reject.
8. Invalid ASGI `more_body` types fail closed.
9. Read-only backend profile ke malformed Unicode ko sanitized 503 mein badla.
10. Android profile presentation validator isolated UTF-16 surrogates reject karta hai, valid emoji allow karta hai.

Synthetic ASGI/FastAPI aur math intake tests add/update kiye; profile Unicode ke liye fake-DB/HTTP aur pure Kotlin host tests add kiye. Real proxy/ASGI-server combinations, Mongo replica, full Android build/device aur security/privacy review **abhi pending** hain. Full backend **677 passed, 17 skipped, 9 warnings**; source checks **31 passed**; profile, math aur OTP Kotlin host checks, `pip check`, compileall aur `git diff --check` passed. Ye changes phases 09, 10, 31 aur 68 ko partial progress dete hain; consolidated checklist se koi entry remove nahi ki gayi.

## Latest incremental verification — calculator framing and profile safety

- `/tools/math` now reuses bounded request framing/encoding collection with its own 2 KiB cap, 1,024-fragment limit and five-second deadline; added synthetic malformed/duplicate framing, encoding, disconnect and fragmentation tests. This is application-level intake, not a proxy/edge or load-test guarantee.
- Profile editing remains **disabled**. An experimental expected-value approach was removed: it cannot prevent ABA/stale writes after values revert, and the installed Motor/PyMongo `update_one` signature does not accept the proposed `maxTimeMS` keyword. Do not rely on passing fakes as proof of actual driver or replica behavior. A durable revision/migration, unknown-write outcome and retry policy, collation/session-race design and live replica testing remain pending. `GET /auth/profile` and the Android display stay read-only.
- Backend full suite: **659 passed, 17 skipped, 9 warnings**; skipped integrations include live replica checks. Source suite: **31 passed**; `pip check`, compileall and `git diff --check` passed. Kotlin profile presentation, math form and OTP host checks passed; these are not Android build, lifecycle or network tests.
- No real Mongo replica, Android SDK/NDK/device, deployed proxy, Brevo, or hosted CI validation was performed.

## Phases 91–95 — Release readiness checks

- [x] ✅ Disconnected bounded local digest comparison with synthetic host tests; no download, signature check or install.
- [x] ✅ Additional bitmap fake failure/cleanup checks and unexecuted performance/OEM device test plan.
- [x] ✅ Limited source security audit, documented release blockers and selected signing-container ignore patterns; no full secret/history scan.
- [x] ✅ Regression tests for absent billing/update/owner mutation endpoints and anonymous agent/owner rejection.
- [ ] ⏳ Trusted OTA source/signing/rollback, real performance/OEM/device tests, independent security review, transactional billing/quota and live DB/provider tests remain pending.
- [ ] ⏳ See `docs/RELEASE_READINESS_AUDIT.md` and `docs/PERFORMANCE_OEM_TEST_PLAN.md`; do not use for real accounts, payments or secrets.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **493 passed, 15 skipped, 9 warnings**; no live database/provider.
- ✅ `python3 -m unittest discover -s tests -q` — **24 passed**; source/XML/host checks only.
- ✅ `android-app/tools/run_update_digest_host_checks.sh` and `run_image_fake_checks.sh` — synthetic local data/fakes, no Android runtime or signed APK.
- ⏳ No official Android build, device/OEM measurement, full secret scan, real release or live integration.

## Phases 96–100 — Tests, legal and launch planning

- [x] ✅ Synthetic Android JUnit source plus host shim, expanded wake-config boundaries and repaired OTP gate host script.
- [x] ✅ Draft privacy/accessibility/terms outline explicitly not approved for publication; no legal compliance claim.
- [x] ✅ Read-only pinned-action backend/source CI configured and parsed locally; hosted run remains unverified. Signed Android release remains a scaffold.
- [x] ✅ Deployment readiness and blocked staging-only launch rehearsal checklists with explicit evidence requirements.
- [ ] ⏳ Official Android build/device/instrumentation, legal review, GitHub CI run, signed release, real deployment/backup/mail/provider tests and full rehearsal remain pending.
- [ ] ⏳ See `docs/TEST_AND_RELEASE_STATUS.md`, `docs/LEGAL_DRAFT.md`, `docs/DEPLOYMENT_READINESS.md` and `docs/LAUNCH_CHECKLIST.md`. Not ready for real accounts or payments.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **493 passed, 15 skipped, 9 warnings**; no live database/provider.
- ✅ `python3 -m unittest discover -s tests -q` — **26 passed**; source/XML/host checks.
- ✅ Preview JUnit-shim, synthetic wake and fake-OTP-gate host checks; no Android runtime or real JUnit runner.
- ✅ CI YAML parsed locally; public pinned action tags checked. No hosted Actions run.
- ⏳ No official Android build, emulator/device, actual release/deployment or completed launch rehearsal.

## Latest incremental verification — signup guards and Motor grouped reads

- Signup verification and resend now add MongoDB `$type` checks to eligibility predicates, including fresh verification user-update conditions, to avoid matching malformed scalar-field arrays; resend validates cooldown timestamp types. Missing legacy generation remains supported, while malformed records fail closed. Tests include a simplified Mongo-like fake matcher, not an implementation of MongoDB semantics; check real legacy records and BSON/query behavior before rollout.
- Signup verification now has four actual Motor/scripted-wire tests for success, wrong OTP, user conflict/abort and commit error; these inspect transaction commands and token ordering, but mock replies do not execute queries or prove replica consistency, failover or mail delivery.
- Health and integrity concurrent reads now wrap Motor-returned Futures in coroutines before `TaskGroup.create_task`. Future-returning fake success/cancellation tests and two actual Motor/scripted-wire concurrent read tests pass. Cancellation of the local Future is not proof that the database server stopped work; integrity metadata is still not attestation.
- Full backend suite: **752 passed, 17 skipped, 9 warnings**; source checks **31 passed**; `pip check`, compileall and `git diff --check` passed. Skipped tests include live MongoDB integration; no real replica set, Brevo, hosted CI, Android build or device was exercised. All consolidated phases and blockers remain open.

## Latest incremental verification — bounded JSON and context retention

- Auth/integrity bounded JSON precheck and the separate `/tools/math` parser reject numeric literals like `1e999` that parse to non-finite floats; finite float notation remains accepted by the precheck. Synthetic ASGI and FastAPI tests cover nested values, error privacy and both paths. This is application-level intake, not proxy/edge protection or a claim that other routes are covered.
- The disconnected context-memory prototype caps each task at the earliest of its original token expiry, session expiry and absolute TTL. Subsequent refreshed principals do not extend an existing task; checks use wall and monotonic deadlines. Clock-controlled tests cover expiry, rollback/forward jumps, lazy pruning and invalid wall clocks. No background erasure, logout/stop integration, fresh revocation check, cross-worker history or agent connection was added.
- Full backend suite: **765 passed, 17 skipped, 9 warnings**. Source suite **31 passed**; `pip check`, compileall and `git diff --check` passed. Mongo replica, provider, hosted CI and Android/device tests remain unrun. No consolidated entry has been completed or removed.
- After a workspace restore warning, all 354 files in the available saved patch matched the workspace under a reverse-apply check. The ignored Python environment was recreated from pinned development requirements; ignored third-party Android build/compile tools were not restored or tested in this batch.

## Pending phases
- [ ] **01–20:** Docker/live MongoDB replica-set, Brevo delivery, auth/session recovery and concurrency verification; owner logout live verification aur production operations pending.
- [ ] **21–50:** Official Android build/device testing, real TLS/signing configuration, privacy/permission/overlay lifecycle aur production security validation pending.
- [ ] **51–60:** Real offline wake-word engine/model and VAD, verified recognition and general speech output, barge-in, wake bridge aur complete offline commands (partial previews only).
- [ ] **61–70:** Functional guarded Gemini agent and execution, integrated context/image/math/recovery, durable quota aur reconciled usage accounting (scaffolding only).
- [ ] **71–80:** Real accessibility/vision automation, safe execution, task state machine, confirmation guards aur privacy (71–80 synthetic/manual/advice previews only; OTP task remains experimental source).
- [ ] **81–90:** Real quota enforcement, UPI orders, Brevo activation, redemption, owner ledger aur admin tools (81–90 static/disconnected previews and experimental owner sign-in only).
- [ ] **91–100:** Actual OTA, device profiling/OEM checks, independent security review, tests, legal, CI/release, deployment aur launch rehearsal (91–100 host/source previews, drafts and plans only; backend CI not yet run on GitHub).

## External setup and decisions — pending

- [ ] MongoDB deployment, backup aur free-tier limits confirm karna.
- [ ] Brevo transactional account, sender/domain verification, SMTP credentials aur delivery testing set up karna. Secrets repository ya chat mein share na karein.
- [ ] Gemini model availability, current pricing, input/output quota caps, privacy terms aur budget controls verify karna.
- [ ] Android release signing key, official download location aur certificate pin rotation plan establish karna.
- [ ] Offline wake-word engine/model ki licensing, training, accuracy aur device performance validate karna.
- [ ] Hosting, domain, mailbox aur provider quotas ke actual costs verify karna; ₹0 fixed hosting ek target hai, guarantee nahi.

## Progress update rule

Har phase ke baad is file mein completed work, test commands/results, skipped checks aur blockers update karo. Sirf placeholder ya unverified feature ko complete mark mat karo.
