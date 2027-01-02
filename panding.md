# Firangi — Pending Work & Progress

Pura 100-phase roadmap: [phase.md](phase.md).

## Numbered pending tasks — main checklist

**Total: 820 individual tasks**: 218 completed aur 602 pending, 100 phases aur 5 shared categories mein. Partial code, mocks, drafts ya plans ko completion mat samjho. Ek task tabhi check/remove karo jab uska implementation aur zaroori verification poora ho; task numbers stable rakho.

**Supabase migration started, not cut over:** Opt-in debug-only Android direct user signup/login built in #53310296793; synthetic 16-case mode smoke #53311092170 and 161-case legacy-mode regression #53310302323 passed. First smoke #53310299650 failed a loading-timing assertion and was corrected; actual Supabase project/email/device login remains unverified. Owner login and legacy backend migration remain disabled/unimplemented. See `docs/SUPABASE_ANDROID_AUTH.md`. `docs/SUPABASE_MIGRATION.md` tracks an isolated Supabase Auth client with 44 synthetic HTTP/configuration tests. Fresh SQL foundation at `supabase/firangi_fresh_setup.sql` passed local PGlite role/RLS checks; owner chose no old-data migration and will run it manually. Legacy MongoDB backend and legacy Android login are unchanged; no real Supabase project or user data was touched. Database replacement, endpoint/session migration, owner authorization, deployment and end-to-end tests remain pending. No task checked.

**Latest Android debug verification:** [Run #53303896275](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303896275) on `ee8ec3d` passed Android debug assembly, JVM/host checks and 145 API 35 emulator cases with zero failures/skips. The genie resource, synthetic drag/accessibility callbacks, overlay rotation activity status, fake local task and identity tests and download checks were exercised; this is not real-device/OEM, TalkBack, arbitrary third-party app or production safety evidence. [APK-only run #53303893901](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303893901) built a development debug APK from the same commit. Local branding/foundation checks: 28 passed, 7 subtests passed. Tasks 287, 291, 292, 293 (free drag replacing snap at user request) and 533 restored as qualified complete. Cross-app accessibility/typing remains disabled.

**Session-collation hardening (partial):** [Manual run #53139185548](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53139185548) at `aec3472` passed backend/source, disposable single-node Mongo with no skips, container and planned failover jobs; Android jobs were in progress when recorded. Five live synthetic tests check user/owner session-touch races, profile reads and logout under case-insensitive collection defaults. The covered operations use explicit simple collation; unrelated authorization and mutations are not yet comprehensively audited. Local backend 1081 passed / 115 skipped; repository checks 57 passed. Earlier revision `34c6488` failed tests because a shared test fake had not been updated; corrected in `64e0ec1`. No task newly completed.

**Permission-dashboard verification (partial):** [Manual run #53135591873](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53135591873) on `5d4e7d9` passed all CI jobs, including API 35 debug suite (108 cases, no skips) and targeted API 28/32/33/35 matrix (five cases per version, no skips). Settings guidance on synthetic denial, initial status and overlay refresh were tested. Real OS denial dialogs, notification grant/revocation, microphone foreground-service/device behavior, OEM and independent TalkBack review remain open. Earlier app-op and dialog test attempts failed and were removed, not counted as evidence. See `docs/PERMISSION_EMULATOR_MATRIX.md`. No new roadmap tasks checked.

**Current route-limit progress:** [Manual run #53130247907](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53130247907) at `e75728a` passed backend/source, disposable Mongo (no skips), planned failover and container jobs; Android jobs were in progress when recorded. The synthetic HTTP matrix exercises rate-limit denials and unavailable behavior for current routes, with fake services and user session dependency; it is not actual deployment, early edge/flood protection or future-route enforcement. Local backend 1081 passed / 110 skipped; repository checks 54 passed. No roadmap task newly completed.

**Current partial verification:** [Manual run #53119319207](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53119319207) on `1ac7241` passed backend/source, disposable Mongo with no skips, container-context/container/edge smoke and planned failover; Android jobs were still running when recorded. Local backend 1037 passed / 110 skipped, repository checks 54 passed; pip check passed. An earlier context-filter run #53119050345 failed synthetic deny cases; corrected in `563ff2b` and rerun. Loopback Uvicorn log canaries and Docker fixtures are not verification of deployed hosting, secrets, platform logs or provider behavior. No task newly completed; tasks 4, 61 and 64 have partial progress.

**Latest CI/log and design verification:** Manual [#53076419688](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53076419688), `f6f2ed3`, verified backend/source, disposable Mongo and planned election, container, Android debug/synthetic release (102 emulator cases, zero failures/skips), and a read-only job that inspected selected logs from completed same-branch run #53075573442. It reported 959 backend passes and 1,062 disposable replica cases without skips, without printing raw logs. Earlier direct API log-download attempts failed; the successful job uses `gh run view --job --log`. An independent-provider, server-verified attestation **design only** is documented; no attestation provider is selected, integrated, independently reviewed or enabled. Local backend 959 passed/103 skipped, source checks 52 passed and pip check passed. See `docs/CI_LOG_INSPECTION.md` and `docs/INDEPENDENT_ATTESTATION_DESIGN.md`.

**Latest local-command and split-policy verification:** Manual [#53071142417](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53071142417), `29db568`, passed backend/source, disposable single-node Mongo, one planned election, container, synthetic release and Android debug: **101 emulator cases, zero failures/skips**, including six synthetic local-command UI/intent tests. Actual system recognizer, other installed handlers, physical devices and provider privacy remain unverified. Synthetic test-key base APK reached sign-in, while installation of the same base with a synthetic signed feature split reached unavailable lockout on API 35 x86_64; official release/real-device split matrix remains pending. Earlier run #53068144738 passed debug cases but failed during synthetic-emulator cleanup; cleanup was fixed and later full runs passed. No live provider, production deployment or independently reviewed approval is implied.

**Current synthetic release verification:** Manual [#53032080622](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53032080622), `2c67d6b`, passed backend/source, disposable Mongo, planned election, container, Android debug (95 emulator cases, no failures/skips), and a prod-flavor, two-pass **throwaway test-key** APK check. R8 obfuscation, one unused resource canary, selected merged-manifest boundaries, four ELF headers, JNI naming and API 35 x86_64 sign-in were checked. This is not a production build, real release key/pins, official distribution, full manifest/resource review or physical-device matrix. Earlier fixture runs exposed and fixed Gradle generated-asset/lint dependency and R8 missing annotation dependencies; fixture-diagnostic iterations also failed before this passing run. Local backend 959 passed / 103 skipped, repository checks 48 passed. Details: `docs/SYNTHETIC_ANDROID_RELEASE.md`.

**Current catalog progress:** Default-off authenticated read-only backend catalog was tested against disposable Mongo on [push #52985868909](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52985868909). Android read-only UI, loading/error and initial accessibility semantics passed synthetic TLS emulator checks in [manual #52986285288](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52986285288): 77 cases, zero failures or skips. Tests do not connect the app to a live deployed server. Seed plans remain inactive; actual prices, deployment, checkout and quota enforcement remain pending.

**Current Android verification:** Manual [#53020197593](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53020197593), `58191ec`, passed backend/source, disposable Mongo, one planned election, container and API 35 emulator: **95 cases, zero failures or skips**, including 8 calculator synthetic TLS/fake-speech UI tests and production speech-controller preflight checks. Synthetic TLS and fake speech are not production backend, real process-death, actual speech provider, TalkBack or physical-device evidence.

**Current gateway verification:** Local real-SDK/synthetic-loopback timeout/error/response tests pass; full backend **941 passed / 97 skipped**, source **45 passed**, pip check passed. Gateway remains disconnected and no real provider or user data was contacted. Hosted push [#52963756031](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52963756031) passed backend and disposable Mongo; Android/container/failover were not run on that push. Actual provider behavior and charge reconciliation remain pending.

**Current auth verification:** Manual [#52958438020](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52958438020), `f40f2f5`, passed backend, disposable Mongo, one planned election, container and API 35 emulator (68 cases, zero skips). The later cooldown concurrency tests below were not in this manual run. Hosted push [#52958495323](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52958495323), `42f5f49`, passed backend/source and disposable single-node Mongo with no skips. OTP cooldown tests use fake queues and artificially aged timestamps; seven stale transfer-identity array cases and 17 malformed cooldown/eligibility cases use real BSON. Local backend 930 passed / 97 skipped, source 45 passed and pip check passed. No live mail, production, physical-device or partition/crash proof.

**Current calculator verification:** Exact-rational reference tests independently cross-check arithmetic, linear equations, percentage, GST and EMI values; local backend **930 passed / 69 skipped**, source **45 passed**, pip check passed. This is numerical test evidence, not third-party financial, tax, translation, speech or device approval. Hosted push [#52955808699](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52955808699) passed backend/source and disposable Mongo; Android, failover and container were not run on that push.

**Current mail-budget progress (partial):** `7221baf` adds operator-configured shared Mongo hourly/daily SMTP attempt budgets, including retries and fail-closed behavior; `074d3cf` adds a planned-election synthetic test. Local backend 918 passed / 68 skipped (live DB unavailable), source 45 passed, pip check passed. Hosted [#52952629486](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52952629486) passed backend, disposable single-node Mongo (no skips), planned election, container and Android debug/JVM/API 35 emulator (68 cases, zero skips). Concurrent synthetic SMTP attempts observed shared limits, and a full budget stayed blocked through one planned election. Task 55 remains open: this controls only workers sharing one database, not all provider-account traffic; actual provider quota, external senders, monitoring and production configuration remain unverified. Details and starvation/availability caveats: `docs/MAIL_SEND_BUDGET.md`.

**Latest completed verification:** Manual [#52947720639](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52947720639), `10fc96d`, passed backend, disposable Mongo, planned election, container and Android debug/JVM/API 35 emulator: 68 cases, zero skips; required lifecycle/consent/accessibility classes were present. Local backend 914 passed / 67 skipped, source 45 passed. These are not physical-device, real provider, production or release evidence.

**Earlier completed verification:** Manual [#52946636471](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52946636471), `5348bb3`, passed backend, disposable Mongo, planned election, container and debug/JVM/API 35 emulator: 68 cases, no skips. Listener regrant and activity task removal/orientation use a disposable emulator; they do not prove physical-device, compositor, provider or production behavior.

**Earlier completed verification:** Manual [#52945164544](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52945164544), `bdb4cee`, passed backend, disposable Mongo, planned election, container and debug/JVM/API 35 emulator (66 cases, zero skips), including actual Settings return, shell-changed app-op and static preview semantics. Newer backend/docs changes have push CI; physical-device, human accessibility, production and provider evidence remain pending.

**Earlier completed verification:** Manual [#52943610983](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52943610983), `28ef359`, passed backend, disposable Mongo, planned election, container and Android debug/JVM/API 35 emulator (64 cases, no skips). Critical instrumentation classes were checked for presence. Tests use synthetic notifications, injected keys and mock TLS; no real device, provider or production proof.

**Earlier completed verification:** Manual [#52943064601](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52943064601), `af3f07a`, passed backend, disposable Mongo, planned election, container and debug/JVM/API 35 emulator: 63 cases, zero skips. Listener tests use the app’s own synthetic notification; key events are injected. No physical-device, real sender or production evidence. Newer changes have separate runs in progress.

**Previous completed verification:** Manual [#52941618623](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52941618623), `7ed0401`, passed backend, disposable Mongo, planned failover, container and Android debug/JVM/API 35 emulator (61 cases, zero skips). Storage failure is injected, not a real Keystore failure; four debug ABI ELF headers are not device/release support proof.

**Earlier completed verification:** Manual [#52938752729](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52938752729), `c14ba9b`, passed backend, disposable Mongo, planned failover, container and Android debug/JVM/API 35 emulator (60 cases, zero skips); debug APK inspection found ELF headers for four expected ABIs. This is not release packaging, ABI execution or real-device support proof. Newer code is not covered.

**Earlier verification:** Manual [#52937904935](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52937904935), `e87026d`, passed backend, disposable Mongo, planned failover, container and Android debug/JVM/API 35 emulator (57 cases, zero skips). Mic consent tests use injected permissions and fake service; no physical mic or provider was exercised. Newer changes are not covered.

**Newer verification:** Manual [#52937267872](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52937267872), `f2c6785`, passed backend/source, disposable single-node Mongo, planned failover, container and Android debug/JVM/API 35 emulator (55 cases, zero skips). Synthetic gesture and UI/transport tests are not physical-device, OEM or real-provider evidence. Newer changes remain under verification.

**Latest full verification:** [Manual run #52936940187](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52936940187), commit `3ac0967`, passed backend/source, disposable single-node Mongo, planned failover, container and Android debug/JVM/API 35 emulator (52 cases, no skips). Newer changes are not covered by this run; physical devices, actual provider delivery, production security/privacy review and releases remain pending.

**Latest partial evidence:** Run [#52936597090](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52936597090) had 51 emulator cases, zero skips and one failure (`FeedbackControlsTest`, activity-context issue subsequently fixed). Its other cases included four overlay-permission tests and three synthetic TLS/Compose sign-out/conflict tests; the overall run is not a pass. New internal reviews cover OTP sender/memory limits, integrity-event retention, and deferred permissions; they are not independent/legal approval. Latest Android, added manifest restrictions and live integrity-event schema tests need hosted reruns. Local source checks **42 passed**.

**Current verification:** [Manual run #52935998081](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52935998081) passed backend, single-node Mongo, planned failover, container, Android debug/JVM aur API 35 instrumentation; accessibility service suppression fix aur disclosure/handle tests included. [Manual #52934719200](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52934719200) passed planned failover after startup probes. Later [run #52936152530](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52936152530) failed a synthetic feedback UI test (Activity context fixed) and one short-expression math test (UUID collision possible; deterministic assertion fixed). Latest changes and new instrumentation remain unverified until rerun. Local backend **908 passed / 66 skipped**, source **41 passed**, pip check and diff check passed. No real provider, physical device or production proof.

**Latest verification (partial):** [Manual run #52933599589](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52933599589) passed backend, disposable Mongo, planned election, container and API 35 Android emulator including overlay grant/denial/revocation. [Push run #52934184658](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52934184658) passed backend/source and live disposable Mongo signup budget/timing tests. Local backend 907 passed / 66 skipped, source 39 passed. [Run #52933832143](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52933832143) also passed Android emulator fallback/resume and feature channel checks. Later Android changes are not yet verified: run #52934010107 failed a test import; fixed in `efab0e8`, and [manual rerun #52934561838](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52934561838) is pending. Its failover job failed during replica initiation with OperationFailure; exact cause unknown. All members are now pinged before initiation, without retrying uncertain writes; a later rerun is needed. No physical device, production, real provider or enumeration-resistance proof.

**Dependencies:** Real accounts, sensitive data, secrets aur payments tab tak use na karo jab tak relevant security, consent, infrastructure aur release blockers close na hon. Agent endpoints fail-closed hain; billing/activation previews working paid flows nahi hain. Mock, scripted-wire aur host checks live replica, provider ya Android device tests nahi hain.

**Latest verification:** Hosted push [52932670666](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52932670666) passed backend/source and disposable single-node replica, including simulated lost-login recovery and synthetic owner-state changes. Manual [52932465992](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52932465992) passed backend, single-node MongoDB, usage-prototype planned-election, container and Android debug/emulator jobs. Fake mail and synthetic data were used. No live provider, operator rotation procedure, physical device, production, partition or crash guarantees. Local backend 907 passed / 64 skipped (including replica tests); source 39 passed, pip check and compileall passed.

**Previous image verification:** Hosted manual [run 52905602935](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52905602935) passed backend, MongoDB single-node, three-node election and container smoke with digest-pinned Mongo images; Android debug job was still running at this update. Hosted push #52905632482 passed backend/source and single-node replica. Local backend 907 passed / 61 skipped; source 39 passed; pip check and compileall passed. Digest pinning is not publisher-signature verification.

**Previous verification:** Hosted [run 52904879983](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52904879983) passed backend/source and disposable single-node replica tests, including integrity alert throttles and cleanup query checks. Manual [run 52904797430](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52904797430) passed three-node planned-election cleanup, backend, single-node Mongo and container jobs; Android job was still running at this update. Tests use synthetic data and fake mail. No production load, actual provider delivery, sharding, partition or crash guarantees.

**Previous verification:** Hosted manual [run 52899658549](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52899658549) passed backend/source, disposable single-node MongoDB, container smoke aur three-node planned-stepdown failover jobs; Android debug/JVM job was still running at this update. Failover covered nonce, limiter, signup verification, login, reset, owner logout aur integrity challenges in one controlled election; uncertain outcomes were not assumed to fail. It does not establish partition/crash/rollback, provider, production or physical-device behavior. Local backend **907 passed, 59 skipped**, source **38 passed**; `pip check`, compileall aur diff check passed. Android accessibility disablement was separately verified by successful manual run #52898320637.

**Previous verification:** Hosted manual [run 52890380706](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52890380706), `a3a9c53`, passed backend/source, disposable single-node replica without skips, container smoke aur Android debug/JVM/API 35 emulator. Synthetic proxy/CA aur fake mail use hue; no real providers, production pins, physical devices ya multi-node failover. Local backend 899 passed, 56 skipped; source 38 passed. Earlier manual runs #52889415261 and #52889670664 failed a CONNECT assertion; corrected before this passing run.

**Previous verification:** Hosted push [run 52887812065](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52887812065), `c47cac7`, passed backend/source aur disposable single-node replica checks (no skips). Local backend 896 passed / 54 skipped, source 38 passed. SMTP tests use actual client against a scripted local STARTTLS server, not real Brevo/inbox; calculator tests use fake authentication and limiter. Manual run [52887575030](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52887575030) on `5d687a4` also passed backend, single-node replica, container, Android debug/JVM and API 35 emulator; synthetic TLS only, production TLS and physical-device testing remain pending.

**Previous verification:** Hosted manual [run 52886318915](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52886318915), `77341b1`, passed backend/source, disposable single-node MongoDB replica (no skips), container smoke including actual proxy-header flag, debug Gradle/JVM and API 35 emulator instrumentation. Emulator network tests used local TLS and a synthetic CA; no real provider, production TLS pins, multi-node failover or physical devices were tested.

**Previous database verification:** Hosted [run 52879872911](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52879872911) on `d07eeff` passed backend/source and all disposable single-node MongoDB replica tests with no skips. It exercised TTL cleanup, OTP expiry/deletion races, legacy signup BSON, shared auth send limits, transfer HTTP, and gated cleanup/login/logout/reset interleavings. Local backend 858 passed, 49 skipped (live integrations unavailable), 9 warnings; source tests 37 passed. This push did not run Android/container smoke. It does not prove multi-node failover, real email/provider delivery, production readiness or physical-device behavior. Node 20 Actions deprecation warning remains.

**Previous Android/container verification:** Hosted [run 52812995194](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52812995194) on `43ef4ff` passed offline backend/source, disposable single-node MongoDB replica (no skips), Docker Compose/backend container smoke, dev-debug Gradle unit/build aur API 35 x86_64 emulator instrumentation (nonempty, no skips). Mongo stop par health ne no-store 503 diya; image non-root chali. Ye **production deployment, real provider, multi-node failover, signed release ya physical OEM device test nahi** hain. Task 731 release/production build pipeline pending hai. Android emulator ke shuru ke attempts 52808848562 aur 52810342986 boot issues se fail hue; AVD path fix karke subsequent runs passed. Purane notes historical hain.

**Latest database verification:** GitHub run [52805785559](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52805785559) on `8e46383` passed offline/source checks and all disposable single-node MongoDB replica tests with no skips. Naye real-DB checks indexes/uniqueness, TTL monitor, nonce expiry, integrity concurrency aur seed recovery cover karte hain. Live mail/provider, multi-node failover, production deployment aur external reviews cover nahi hue. Android build ka latest successful manual run neeche diya hai; is push run par Android intentionally skip hua. Local full backend **854 passed, 30 skipped, 9 warnings**, source **36 passed**; 2 reporter tests separately passed.

**Latest verification:** GitHub manual run [52800538755](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52800538755), commit `e29974c`, par backend/source, disposable **single-node** MongoDB replica integration aur Android dev-debug app + androidTest APK assembly/JVM unit tests jobs **passed**. Device par instrumentation run nahi hua. Locally backend **854 passed, 23 skipped, 9 warnings**, source checks **36 passed**, 19 Kotlin host/fake scripts passed; pip check, compileall aur diff check passed. Local skips mein live replica shamil tha, jise hosted single-node job ne separately exercise kiya. Multi-node failover, live provider, device/OEM, security/legal approval aur release pending hain. GitHub job log archives sandbox se accessible nahi (EOF); job steps/annotations inspect kiye. Purane batch notes apne samay ke historical results hain, current status nahi.

### Phase 01 — Repository

- [x] **Task 1:** Docker Compose configuration verify karo. *Disposable runner par Docker Compose config validate ki aur dev Mongo service start ki; production topology alag pending. Run #52812995194.*
- [x] **Task 2:** Local MongoDB startup verify karo. *Runner-local Docker Compose MongoDB ping karke startup verify hua; standalone dev only. Run #52812995194.*
- [ ] **Task 3:** Repository scaffold ko deployment environment se compare karo. *Disposable CI/development comparison and actual-host gaps recorded in docs/NEXT_30_DEPLOYMENT_REVIEW.md; no production host was selected or inspected.*
- [ ] **Task 4:** Ignore rules ko release/deployment environment se check karo. *Docker context limited to reviewed runtime Python paths; synthetic allow/deny and disposable container smoke passed #53119319207. Secrets in admitted source can still enter; actual release pipeline, history and secrets remain unaudited.*

### Phase 02 — Backend foundation

- [x] **Task 5:** Backend Docker image build karo. *Backend Dockerfile se disposable development image build hui. Run #52812995194.*
- [x] **Task 6:** Backend Docker image run karo. *Built image ko isolated Compose network par chala kar HTTP health verify ki. Run #52812995194.*
- [ ] **Task 7:** Production configuration verify karo. *Synthetic required-field, invalid-value and docs-disabled settings tests passed locally; actual deployment configuration and credentials were not checked.*
- [ ] **Task 8:** Deployment dependency compatibility verify karo. *Local pip check and disposable image pip/health checks passed; actual host/runtime/provider compatibility unknown.*
- [x] **Task 9:** Non-root startup verify karo. *Running container ka configured user aur actual process UID 10001 verify kiya. Run #52812995194.*
- [ ] **Task 10:** Deployment service health verify karo. *Disposable container health and Mongo unavailability checked #53092555233; no deployment health monitoring was verified.*

### Phase 03 — MongoDB

- [x] **Task 11:** Hosted disposable replica CI run inspect karo. *GitHub Actions run #52745125633 aur job annotations inspect kiye; job billing/spending-limit condition se start nahi hua.*
- [x] **Task 12:** Live collections create karke verify karo. *Disposable database par configured indexed collections aur seed collections create/verify kiye. Run #52805785559.*
- [x] **Task 13:** Live indexes create karke verify karo. *Har configured index ke live name, keys aur configured options verify kiye. Run #52805785559.*
- [x] **Task 14:** Unique indexes test karo. *Saare chhe configured unique indexes par duplicate insert rejection live test ki. Run #52805785559.*
- [x] **Task 15:** MongoDB TTL behavior test karo. *Security nonce TTL monitor ne expired record delete aur future record retain kiya; TTL asynchronous hai. Run #52805785559.*
- [x] **Task 16:** Startup retry test karo. *Bounded transient retry, exhausted retries, errors aur cleanup fake-driver tests pass hue; live outage/failover alag pending. Run #52812995194.*
- [x] **Task 17:** Existing-index conflicts test karo. *Same-name incompatible index live MongoDB par reject hua aur overwrite nahi hua. Run #52805785559.*
- [x] **Task 18:** Transaction flows ko replica set par run karo. *Signup verification aur session-transfer transaction flows disposable replica par chalaye; multi-node failover alag pending hai. Run #52805785559.*

### Phase 04 — Security foundations

- [x] **Task 19:** Live nonce expiry test karo. *Expired nonce ko TTL cleanup se pehle bhi live database par reject kiya. Run #52805785559.*
- [x] **Task 20:** Live nonce single-use concurrency test karo. *Ek live nonce ke 20 concurrent consumers mein exactly ek successful hua. Run #52805785559.*
- [x] **Task 21:** Nonce race aur failover test karo. *Disposable three-node replica par planned stepdown mein concurrent nonce consumers aur election ke baad single-use state test hua; unknown outcomes unknown rahe. Run #52899658549; partitions/crash/production durability alag pending.*
- [ ] **Task 22:** Security configuration verify karo. *Synthetic production Settings boundary tests and current route inventory added; actual configuration, edge controls and independent security review remain pending.*
- [ ] **Task 23:** Secret rotation procedure verify karo. *Synthetic old/new token and OTP behavior, fake limiter windows and disposable Mongo user/owner session rehearsal passed #53109779119; no real secret rotation, approved operator procedure, mailbox recovery or mixed-worker deployment test. See docs/SECRET_ROTATION_REVIEW.md.*
- [ ] **Task 24:** Sensitive endpoints ki independent security review karao.

### Phase 05 — Brevo mail

- [ ] **Task 25:** Brevo sender aur domain configure karo.
- [ ] **Task 26:** SPF configure karo.
- [ ] **Task 27:** DKIM configure karo.
- [ ] **Task 28:** Real inbox delivery test karo.
- [ ] **Task 29:** Bounce aur rejection behavior test karo.
- [x] **Task 30:** Mail retry aur uncertain delivery behavior verify karo. *Actual SMTP client aur local scripted STARTTLS server par acceptance, temporary/permanent DATA rejection, lost response, bounded retry aur TLS failure test hue; real Brevo/inbox delivery alag pending. Run #52887812065.*
- [ ] **Task 31:** Durable mail outbox implement karo. *Payload-free, disconnected Mongo state-transition experiment added; single-node disposable replica tests passed in run #53116418781, including synthetic process exits and lost responses. No message payload, auth integration, encryption, worker, provider delivery or operational recovery implemented. See docs/DURABLE_MAIL_OUTBOX_DESIGN.md.*
- [ ] **Task 32:** Mail recovery procedure implement/test karo. *Failure cases and prerequisites documented in docs/DURABLE_MAIL_OUTBOX_DESIGN.md; provider-specific operator recovery, live delivery, monitoring and tested durable recovery remain pending.*

### Phase 06 — Initial seed

- [x] **Task 33:** Isolated database mein owner seed test karo. *Disposable database mein owner seed aur model validation pass hui; real owner bootstrap alag pending hai. Run #52805785559.*
- [x] **Task 34:** Isolated database mein settings seed test karo. *Disposable database mein settings seed aur modified setting preservation verify hui. Run #52805785559.*
- [x] **Task 35:** Isolated database mein release seed test karo. *Disposable database mein unpublished release seed aur model validation verify hui. Run #52805785559.*
- [x] **Task 36:** Seed rerun aur idempotency test karo. *Live database reseed par records duplicate nahi hue aur settings/plan values preserve hui. Run #52805785559.*
- [x] **Task 37:** Partial seed failure recovery test karo. *Synthetic release-write failure ke baad real disposable DB par rerun ne partial seed recover kiya. Run #52805785559.*
- [x] **Task 38:** Seed conflict recovery test karo. *Legacy owner conflict reject hua; test-only manual repair ke baad disposable DB seed pass hua. Run #52805785559.*
- [x] **Task 39:** Safe owner bootstrap procedure banao. *Bootstrap CLI ko explicit URI + matching named target se fail-closed kiya; controlled procedure aur disposable replica create/rerun tested. Real production approval/recovery separate pending. Run #52885376407.*
- [ ] **Task 40:** Owner credential rotation procedure banao. *Draft safety requirements aur synthetic replica checks add hue; reviewed tool, operator-approved procedure, real recovery aur independent review pending. See docs/OWNER_CREDENTIAL_CHANGE_DESIGN.md.*

### Phase 07 — Plan seed

- [x] **Task 41:** Live database mein inactive plan records verify karo. *Disposable live DB mein starter, pro, ultra aur owner plans inactive verify kiye. Run #52805785559.*
- [x] **Task 42:** Plan reseed par existing values preserve hona verify karo. *Live reseed ne modified price aur nested quota preserve kiye. Run #52805785559.*
- [ ] **Task 43:** Real plan prices decide karo.
- [ ] **Task 44:** Plan limits decide karo.
- [ ] **Task 45:** Plan activation policy decide aur implement karo.
- [ ] **Task 46:** Owner access policy decide aur implement karo.

### Phase 08 — Storage models

- [x] **Task 47:** Storage models ka live BSON roundtrip test karo. *Nau storage record types ka synthetic BSON real disposable MongoDB roundtrip aur revalidation pass hua. Run #52812995194.*
- [x] **Task 48:** Model indexes live verify karo. *Configured storage indexes ke live names, keys aur options verify kiye; production migration alag pending. Run #52805785559.*
- [x] **Task 49:** Sensitive-field handling test karo. *Storage/model tests aur live roundtrip mein protected fields dump se exclude aur storage mein preserve hue; production privacy audit pending. Run #52812995194.*
- [ ] **Task 50:** Future repositories aur routes ke saath model validation test karo.

### Phase 09 — Rate limiting

- [x] **Task 51:** Live concurrent MongoDB rate-limit pipeline test karo. *20 concurrent requests ke live MongoDB rate-limit test mein configured do allowed the. Run #52805785559.*
- [x] **Task 52:** Rate limiter failover test karo. *Majority-write limiter par full bucket, concurrent requests aur nayi primary par continued block test hua. Run #52899658549; ek planned election, nontransactional IP/email buckets aur production load/partition testing pending.*
- [x] **Task 53:** Trusted proxy aur client IP behavior test karo. *Uvicorn loopback tests ne disabled, untrusted aur trusted proxy peer behavior verify kiya; hosted container smoke ne running process ka proxy-header flag verify kiya. Run #52886318915; deployed proxy configuration separately pending.*
- [ ] **Task 54:** Har future endpoint ke liye rate-limit coverage decide karo. *Current 23 business routes inventoried; synthetic HTTP matrix checks route-level bucket denials, unavailable behavior and reviewed exceptions. It does not enforce future route policy or test real edge; early invalid/unauthenticated traffic and deployment protections remain pending. See docs/ROUTE_ABUSE_INVENTORY.md.*
- [ ] **Task 55:** Provider-wide send budget implement karo. *Partial: shared-database per-attempt hourly/daily guard for configured SMTP and retries implemented; provider-account-wide scope, external sender coordination, actual quota and production verification pending. Disposable Mongo and planned-election synthetic tests passed run #52952629486; see `docs/MAIL_SEND_BUDGET.md`.*
- [ ] **Task 56:** Edge abuse controls implement karo. *Internal NGINX reference implements peer rate/connection/body limits and selected forwarded-header controls; synthetic single-peer tests passed #53100374343. No deployed TLS edge, trusted proxy chain, distributed abuse testing or production tuning; see docs/EDGE_PROXY_REFERENCE.md.*
- [x] **Task 57:** Relevant endpoint cooldowns cover karo. *Current signup resend, password-reset, session-transfer aur owner-2FA mail paths enforce 60-second server-time cooldowns; two service instances, concurrent attempts, blocked immediate retry aur artificially elapsed recovery tested on disposable Mongo in run #52958495323. Fake queue only; future endpoints, actual provider and edge abuse remain separate.*

### Phase 10 — Errors/health

- [x] **Task 58:** Live health reads aur read failures test karo. *Container test mein live health read aur MongoDB stop ke baad no-store 503 verify hua; production deployment alag pending. Run #52812995194.*
- [x] **Task 59:** Maintenance policy enforcement verify karo. *Production HTTP gate checked with fake ASGI tests and majority-written on/off/malformed transitions on a disposable Mongo replica, including real ASGI requests (#53095820837). Exact health/authenticated-logout exemptions and fail-closed errors apply; already-admitted work, non-HTTP/background jobs, mixed versions and real deployment remain outside this test.*
- [ ] **Task 60:** Proxy logs ki privacy review karo. *Internal reference disables access/error logs and synthetic query marker absent in container logs (#53100374343); actual proxy, platform/CDN logs, sanitized observability and privacy review remain pending.*
- [ ] **Task 61:** Hosting logs aur redaction review karo. *Loopback Uvicorn/server and app-formatter tests check synthetic request/exception canaries with access logs disabled; actual hosting, third-party, retention and collection logs remain unreviewed.*
- [ ] **Task 62:** Monitoring implement aur verify karo. *Opt-in probe plus standalone transition-based watcher and synthetic loopback tests pass #53114157760 / #53114211784. They are not scheduled/deployed and do not verify providers, backups, real uptime or process supervision; see docs/HEALTH_WATCH_REFERENCE.md.*
- [ ] **Task 63:** Alerting implement aur verify karo. *Opt-in generic HTTPS webhook watcher sends fixed events; loopback HTTP/TLS, thresholds, outage/recovery and ambiguous delivery tests pass #53114157760 / #53114211784. No real provider/channel, on-call owner, durable incident state, deployed supervision or production delivery verified.*
- [ ] **Task 64:** Production error handling verify karo. *Loopback synthetic handled/unhandled and post-stream errors tested; actual production ingress, platform and deployed failure behavior remain unverified.*
- [x] **Task 65:** Proxy par no-store behavior verify karo. *Isolated reference NGINX tested against deliberately cacheable synthetic upstream and real disposable API; no-store passed for 200/404/413/429/502 and an upstream outage, plus real API 200/503 (#53100374343). Actual production ingress/CDN and caches remain unverified.*

### Phase 11 — Signup

- [x] **Task 66:** Isolated database par signup test karo. *Disposable MongoDB par signup flow tested; mail queue fake thi, real Brevo alag pending. Run #52805785559.*
- [ ] **Task 67:** Brevo ke saath signup flow test karo.
- [x] **Task 68:** Duplicate signup behavior test karo. *Live concurrent duplicate signup par ek user, ek OTP aur ek fake queued mail bani. Run #52805785559.*
- [ ] **Task 69:** Account enumeration aur timing test karo. *Progress: In-process signup HTTP par generic responses aur chhote synthetic new/duplicate timing samples record hue (single-node replica, run #52934184658); yeh statistical non-enumeration proof ya production assessment nahi hai.*
- [x] **Task 70:** Signup abuse controls test karo. *In-process HTTP aur disposable single-node Mongo replica par default per-email aur per-IP signup budgets, 429/Retry-After, queue aur denied-account checks pass hue; real edge/provider abuse aur production load alag pending. Run #52934184658.*
- [x] **Task 71:** Unverified-account cleanup test karo. *Disposable Mongo TTL test expired unverified record delete, future unverified aur expired verified record retain karta hai; asynchronous behavior.*
- [x] **Task 72:** Lost email recovery test karo. *Replica par initial synthetic queued email ko lost maan kar resend aur new-code verification test ki; actual provider delivery alag pending. Run #52885376407.*
- [x] **Task 73:** Delayed email recovery test karo. *Replica par late initial synthetic OTP resend ke baad reject aur naya OTP accept hua; actual delivery timing alag pending. Run #52885376407.*
- [ ] **Task 74:** Reliable signup mail delivery implement karo.

### Phase 12 — Signup verification

- [x] **Task 75:** Replica set par OTP consume transaction verify karo. *Live replica par OTP consumption transaction aur concurrent single winner verify hua. Run #52805785559.*
- [x] **Task 76:** Replica set par email verification transaction verify karo. *Live replica verification transaction mein user verified aur OTP consumed hua. Run #52805785559.*
- [x] **Task 77:** Replica set par first-session creation verify karo. *Replica transaction ke successful token ko live ActiveSessionGuard aur stored session se verify kiya. Run #52812995194.*
- [x] **Task 78:** OTP TTL race test karo. *Gated live transaction mein OTP expiry aur simulated deletion read/write ke beech test hue; actual TTL monitor separate test mein chala.*
- [x] **Task 79:** Verification failover test karo. *Gated signup verification transaction ko planned stepdown par aur independent naya verification elected primary par test kiya; returned token/OTP/session state aur uncertain outcome inspect hua. Run #52899658549; real mail aur crash/partition pending.*
- [x] **Task 80:** Duplicate confirmation test karo. *Live replica par paanch concurrent verification confirmations mein sirf ek token mila. Run #52805785559.*
- [x] **Task 81:** Lost verification response recovery test karo. *Lost verification response simulate karke password-authenticated transfer se naya session aur old-token revocation replica par test hua; fake mail, UX pending. Run #52885376407.*

### Phase 13 — OTP resend

- [x] **Task 82:** Live BSON aur legacy signup records ki compatibility verify karo. *Legacy missing-generation BSON verification aur resend generation migration single-node replica par test hui.*
- [x] **Task 83:** Concurrent resend aur verification test karo. *Concurrent resend aur verification live replica par exercise hua; dono valid outcomes verify hue. Run #52805785559.*
- [x] **Task 84:** Resend cooldown live test karo. *Immediate repeated resend live MongoDB server-time cooldown se block hua. Run #52805785559.*
- [x] **Task 85:** Shared resend limits live test karo. *Real Mongo limiter ke saath signup resend, password reset aur transfer HTTP requests ka shared send budget test hua; fake mail queue.*
- [x] **Task 86:** OTP generation invalidation test karo. *Resend ke baad purana OTP reject aur naya OTP accept hua live replica par. Run #52805785559.*
- [ ] **Task 87:** Provider-wide resend abuse controls test karo.
- [ ] **Task 88:** Real inbox OTP delivery test karo.
- [ ] **Task 89:** Resend delivery recovery test karo.

### Phase 14 — Login lock

- [x] **Task 90:** Live atomic one-session issuance test karo. *Live concurrent login test mein sirf ek session issue hua. Run #52805785559.*
- [x] **Task 91:** Simultaneous login races test karo. *Chhe concurrent login attempts ka conflict behavior live database par verify hua. Run #52805785559.*
- [x] **Task 92:** Session expiry boundary test karo. *Live replica par server time se future session accepted aur past session rejected; tests near boundary include scheduling margin. Run #52812995194.*
- [x] **Task 93:** Session idle boundary test karo. *Live replica par 30-minute idle limit ke dono taraf server-time values test ki; scheduling margin use hua. Run #52812995194.*
- [x] **Task 94:** Login conflict UX complete aur test karo. *API 35 emulator par synthetic TLS responses ke saath cancel, alag request/confirmation, password clearing aur replacement-token UI flow pass hua. Run #52936597090: overall run ek unrelated feedback test se fail hua; reporter ne sirf wahi failure aur zero skips bataye. Real mail/device pending.*
- [x] **Task 95:** Login failover test karo. *Gated login session issuance ko planned election par aur separate fresh login elected primary par test kiya; unknown write ko failed nahi maana. Run #52899658549; other failure modes aur recovery pending.*
- [x] **Task 96:** Login recovery test karo. *Simulated lost login response ke baad HTTP conflict, password-authenticated OTP transfer, old-token rejection aur new-token acceptance real single-node replica/limiter par test hue. Run #52932670666; fake mail, real device aur compromised-credential recovery pending.*

### Phase 15 — Session transfer

- [x] **Task 97:** Replica set par password aur email OTP transfer flow test karo. *Real replica-backed in-process HTTP flow ne wrong password reject, valid password + synthetic email OTP transfer, old token rejection aur replay test kiya; real mail pending.*
- [x] **Task 98:** Transfer ke baad stale token rejection test karo. *Live replica transfer ke baad previous session token reject aur naya token accept hua. Run #52805785559.*
- [x] **Task 99:** Transfer ke baad old token rejection test karo. *Replica transfer ke baad old token reject aur new token accept hua. Run #52812995194.*
- [x] **Task 100:** Transfer aur logout race test karo. *Live replica par concurrent logout/transfer interleavings aur purane token rejection verify hue. Run #52805785559.*
- [x] **Task 101:** Transfer aur password reset race test karo. *Concurrent transfer/reset transaction test ne successful reset ke baad old aur issued transfer tokens reject verify kiye; ek scheduling, not exhaustive.*
- [ ] **Task 102:** Transfer OTP ki real delivery test karo.
- [x] **Task 103:** Lost transfer response recovery test karo. *Lost transfer response simulate karke cooldown aur new password/OTP transfer ke baad replacement session aur lost token revocation test hua; fake mail. Run #52885376407.*

### Phase 16 — Active-session guard

- [x] **Task 104:** Real replica par user session guard verify karo. *Real single-node replica par user session guard aur state-change interleavings test hue. Run #52812995194.*
- [x] **Task 105:** Real replica par owner session guard verify karo. *Real single-node replica par owner session guard aur state-change interleavings test hue. Run #52812995194.*
- [ ] **Task 106:** Har future protected route par appropriate guard lagao.
- [ ] **Task 107:** Sensitive writes mein current session atomically check karo. *Partial: transfer start/confirmation now require scalar live session identity inside transactions; stale array mutations tested in #52958495323. This does not cover all sensitive writes.*
- [ ] **Task 108:** Sensitive writes mein session version atomically check karo. *Partial: transfer transactions require a matching scalar version, tested against stale array mutations in #52958495323; coverage of all sensitive writes remains pending.*
- [ ] **Task 109:** Sensitive writes mein account state atomically check karo. *Partial: reset request and transfer transactions now reject malformed scalar eligibility/session fields; tested with synthetic malformed BSON in #52958495323. Coverage of all sensitive writes remains pending.*
- [x] **Task 110:** In-flight work ke session rechecks design karo. *In-flight session recheck aur atomic write fence ka design docs/SAFE_AUTHORIZATION_DESIGN.md mein; implementation aur review pending.*
- [x] **Task 111:** Streams ke session rechecks design karo. *Stream lifetime, non-touching recheck, fail-closed teardown aur test policy docs/SAFE_AUTHORIZATION_DESIGN.md mein; stream implementation pending.*
- [x] **Task 112:** Pre-auth edge limits design karo. *Pre-auth edge limits, trusted proxy boundary, fail-closed aur deployment tests ka design docs/SAFE_AUTHORIZATION_DESIGN.md mein; deployment pending.*

### Phase 17 — Logout

- [x] **Task 113:** Live logout aur transfer races test karo. *Replica par simultaneous logout/transfer ke dono accepted outcomes aur old-token rejection verify hue. Run #52812995194.*
- [x] **Task 114:** Live logout aur cleanup races test karo. *Gated replica test mein cleanup/logout dono orderings ne session ek baar revoke kiya.*
- [x] **Task 115:** Logout ke baad stale token rejection test karo. *Replica logout ke baad purana token guard ne reject kiya. Run #52812995194.*
- [x] **Task 116:** Offline local sign-out UX complete karo. *Confirmation, cancellation, local credential removal aur unconfirmed-server warning synthetic TLS/Compose ke saath API 35 emulator par test hue. Run #52937267872; real-device role tests aur reconciliation alag pending.*
- [ ] **Task 117:** Uncertain server revocation recovery UX complete karo. *Synthetic TLS/Compose emulator par user aur owner 503 ke baad local clear, role-aware warning, no automatic replay aur user transfer guidance test hue: run #52943610983. Reliable server reconciliation aur real-device/provider recovery pending.*
- [x] **Task 118:** Owner logout replica race aur failover test karo. *Three-node planned election par concurrent owner logout, persisted state aur stale token check; healthy elected primary par independent 10-way race mein ek success. Run #52899658549; partitions/crash pending.*
- [ ] **Task 119:** Role-specific Android logout device par test karo. *Injected encrypted-preference commit failure aur synthetic user sign-out UI API 35 emulator par pass hue: run #52941618623. Earlier fixture runs #52938903200 and #52940315979 failed; physical-device, real keystore failures aur role-specific validation pending.*

### Phase 18 — Password reset

- [x] **Task 120:** Replica set par password reset aur login concurrency test karo. *Gated single-node replica tests mein reset-before-login aur login-before-reset orderings verify hue; failover pending.*
- [x] **Task 121:** Password reset aur transfer concurrency test karo. *Concurrent replica reset/transfer test ne post-reset token revocation aur password state verify ki; ek scheduling, not exhaustive.*
- [x] **Task 122:** Reset replay prevention test karo. *Replica par successful password reset OTP replay reject hua, version dobara nahi badha. Run #52812995194.*
- [x] **Task 123:** Reset ke baad session revocation test karo. *Replica password reset ke baad purana active session guard ne reject kiya. Run #52812995194.*
- [x] **Task 124:** Reset OTP TTL behavior test karo. *Live reset OTP expiry rejection aur asynchronous TTL monitor deletion/future retention verify hua.*
- [x] **Task 125:** Reset failover test karo. *Gated reset transaction ko planned stepdown par snapshot se password/OTP/session consistency check ki; nayi primary par separate reset aur replay rejection verified. Run #52899658549; real delivery aur other failures pending.*
- [x] **Task 126:** Reset rate limiting verify karo. *In-process HTTP par real Mongo email send/verify budgets aur 429 Retry-After test hue; reset handler test double, live provider pending.*
- [ ] **Task 127:** Reset mail delivery test karo.
- [ ] **Task 128:** Password reset ki security review karao.

### Phase 19 — Owner login

- [x] **Task 129:** Fresh owner authentication live test karo. *Synthetic owner ke password authentication aur owner token issuance replica par test hue. Run #52812995194.*
- [x] **Task 130:** Optional owner email 2FA live test karo. *Synthetic owner ke email-OTP flow ka replica test pass hua; fake mail queue, real delivery pending. Run #52812995194.*
- [ ] **Task 131:** Owner mail delivery verify karo.
- [x] **Task 132:** Owner lockout aur recovery test karo. *Disposable single-node replica par owner OTP attempt lockout/new challenge aur HTTP login rate-limit/window recovery test hua; fake mail aur artificially aged cooldown/window. Real compromised-credential recovery, delivery aur failover alag pending. Run #52889325234.*
- [ ] **Task 133:** Owner credential change procedure banao. *Draft safety requirements aur synthetic replica checks add hue; reviewed tool, operator-approved procedure, real recovery aur independent review pending. See docs/OWNER_CREDENTIAL_CHANGE_DESIGN.md.*
- [ ] **Task 134:** Owner 2FA change procedure banao. *Draft safety requirements aur synthetic replica checks add hue; reviewed tool, operator-approved procedure, real recovery aur independent review pending. See docs/OWNER_CREDENTIAL_CHANGE_DESIGN.md.*
- [x] **Task 135:** Experimental owner logout live verify karo. *Experimental owner logout replica par session revoke karta hai aur old token reject hota hai. Run #52812995194.*

### Phase 20 — Cleanup/owner guard

- [x] **Task 136:** Idle session expiry live test karo. *User aur owner idle sessions replica par reject aur cleanup se clear hue. Run #52812995194.*
- [x] **Task 137:** Cleanup aur touch race test karo. *Gated cleanup se pehle simulated concurrent touch par fresh session intact raha; single-node only. Run #52812995194.*
- [x] **Task 138:** Cleanup aur login race test karo. *Replica gated cleanup ke saath login replacement aur cleanup-first ordering mein naya session preserve hua.*
- [x] **Task 139:** Multiple cleanup workers test karo. *Teen simultaneous cleanup workers ne stale sessions ek-ek baar revoke kiye aur fresh session preserve kiya. Run #52812995194.*
- [ ] **Task 140:** Cleanup indexes aur sharding assumptions verify karo. *Disposable single-node fixture par query execution statistics aur session TTL-index absence test hue; deployment-specific indexes aur sharding verification pending. Run #52904879983.*
- [x] **Task 141:** Owner/user role isolation test karo. *User aur owner tokens corresponding guards mein accept aur cross-role reject hue live replica par. Run #52812995194.*
- [x] **Task 142:** Cleanup load aur failover test karo. *Four cleanup workers, 180 stale/20 fresh synthetic sessions aur bounded follow-up passes ke saath disposable three-node planned election test hua. Run #52904797430; production capacity, partitions aur sharding pending.*
- [ ] **Task 143:** Owner business routes implement karo.
- [ ] **Task 144:** Owner mutations mein atomic authorization implement karo.

### Phase 21 — Android build

- [x] **Task 145:** Official JDK 17 environment configure karo. *Hosted manual Android job ne JDK 17 configure karke build aur tests chalaye. Run #52812995194.*
- [x] **Task 146:** Official Android SDK configure karo. *Hosted manual Android job ne Android SDK platform 35 aur build tools configure kiye. Run #52812995194.*
- [x] **Task 147:** Official Android NDK configure karo. *Hosted manual Android job ne NDK 27 configure kiya; debug native code emulator par chala. Run #52812995194.*
- [x] **Task 148:** CMake aur Gradle dependencies configure karo. *Hosted manual job ne CMake 3.22.1 aur Gradle dependencies se debug build chalaya. Run #52812995194.*
- [x] **Task 149:** Android development build chalao. *Official Gradle dev-debug app aur test APK assemble pass hue; release build alag pending. Run #52812995194.*
- [ ] **Task 150:** Android production build chalao. *Progress: prod-flavor throwaway test-key fixture built in #53032080622; actual deployment configuration, official signing and production build pending.*
- [x] **Task 151:** Official Android unit tests chalao. *Official dev-debug JVM unit tests hosted Gradle par pass hue. Run #52812995194.*
- [x] **Task 152:** Emulator/device instrumentation tests chalao. *API 35 x86_64 disposable emulator par instrumentation suite pass hui; physical devices/OEM pending. Run #52812995194.*

### Phase 22 — Release configuration

- [ ] **Task 153:** Merged Android manifest verify karo. *Progress: selected dev-debug and synthetic prod-release merged manifest package, permissions, backup, cleartext and component boundaries checked in #53032080622; full release manifest review pending.*
- [ ] **Task 154:** Release branding verify karo.
- [ ] **Task 155:** Release translations verify karo.
- [ ] **Task 156:** Android backup aur restore verify karo.
- [x] **Task 157:** R8 shrinking verify karo. *Synthetic prod-flavor APK R8 mapping shows obfuscated app classes; test-key APK starts on API 35 emulator. Run #53032080622. Real release and wider functional coverage pending.*
- [x] **Task 158:** Resource shrinking verify karo. *A synthetic unused string was present in prod-debug resources and removed from prod-release by resource shrinking in #53032080622. This is one canary, not a complete resource or translation review.*
- [ ] **Task 159:** Release signing verify karo.
- [ ] **Task 160:** Final APK ka device behavior verify karo.

### Phase 23 — Secure storage

- [ ] **Task 161:** Android Keystore ko real device par test karo.
- [ ] **Task 162:** Encrypted preferences ko device par test karo.
- [ ] **Task 163:** Key invalidation recovery test karo.
- [ ] **Task 164:** Process death ke baad storage behavior test karo.
- [ ] **Task 165:** Secure storage backup aur restore test karo.
- [ ] **Task 166:** Storage upgrade aur migration test karo.
- [ ] **Task 167:** Storage failure recovery test karo.

### Phase 24 — TLS/pinning

- [ ] **Task 168:** Real HTTPS origin independently verify karo.
- [ ] **Task 169:** Primary SPKI pin independently verify karo.
- [ ] **Task 170:** Backup SPKI pin independently verify karo.
- [ ] **Task 171:** Wrong host aur wrong pin device par test karo. *Progress: API 35 emulator par synthetic trusted certificate ka wrong host aur mismatched pins reject hue; production pins aur physical-device tests pending. Run #52890380706.*
- [x] **Task 172:** Proxy aur redirect behavior test karo. *API 35 emulator par real pinned client aur local synthetic HTTPS CONNECT proxy se cross-host redirect follow na hona, bearer proxy CONNECT mein na jana aur target restrictions test hue; real deployment proxy alag pending. Run #52890380706.*
- [x] **Task 173:** TLS outage recovery test karo. *API 35 emulator par synthetic TLS handshake failure ke baad credentials preserve hue aur explicitly retry par session restore hua; real origin/pins aur physical devices alag pending. Run #52887575030.*
- [ ] **Task 174:** Pin rotation test karo. *Progress: API 35 emulator par backup-only synthetic pin accept aur mismatched pins reject hue; production key rotation, rollout aur physical devices pending. Run #52890380706.*
- [ ] **Task 175:** Emergency pin recovery test karo.

### Phase 25 — Native scaffold

- [x] **Task 176:** NDK aur CMake build verify karo. *Debug build ne NDK/CMake library build ki aur emulator JNI instrumentation pass hua; production ABI coverage pending. Run #52812995194.*
- [ ] **Task 177:** Supported ABIs verify karo. *Debug APK contains four expected ABI ELF headers in run #52938752729; only x86_64 executed on emulator, release and real-device ABI matrix pending.*
- [x] **Task 178:** JNI loading test karo. *Debug native library load aur JNI calls x86_64 Android emulator par pass hue. Run #52812995194.*
- [x] **Task 179:** Native code ki R8 packaging test karo. *Synthetic prod-release R8 mapping/DEX, four expected ELF headers and JNI symbol checked; test-key APK passed local guard and reached sign-in on API 35 x86_64 emulator in #53032080622. Other ABIs/physical devices pending.*
- [x] **Task 180:** Native behavior emulator par test karo. *Synthetic native configuration aur mismatch behavior x86_64 emulator par test hua; independent device review pending. Run #52812995194.*
- [ ] **Task 181:** Native behavior real device par test karo.

### Phase 26 — Native integrity signals

- [ ] **Task 182:** Native integrity signals ki real-device availability verify karo.
- [ ] **Task 183:** Native integrity false positives review karo.
- [ ] **Task 184:** Native integrity false negatives review karo.
- [x] **Task 185:** Client heuristics aur trusted attestation ke beech boundary document karo. *INTEGRITY_SIGNALS aur INTEGRITY_BACKEND docs client heuristics aur trusted attestation ki boundary explain karte hain. Run #52812995194.*

### Phase 27 — Local integrity guard

- [ ] **Task 186:** Controlled release signer metadata verify karo. *Synthetic test-only key, asset and APK signature matched in #53032080622; official signing identity and controlled release remain pending.*
- [ ] **Task 187:** Controlled DEX metadata verify karo. *Two-pass synthetic APK DEX digest matched its asset and passed emulator guard in #53032080622; actual controlled release metadata pending.*
- [x] **Task 188:** Split APK policy decide aur test karo. *Until all splits have a reviewed digest format, reject any installed split. JVM boundary cases and test-key base + actual synthetic signed feature-split install verified API 35 x86_64 unavailable lockout; standalone base reached sign-in. Run #53071142417. Official release, other splits and devices remain separate.*
- [ ] **Task 189:** Release build integrity guard verify karo. *A synthetic valid release-flavor fixture reached sign-in in #53032080622; negative release runtime cases, official artifact and physical devices remain pending.*
- [ ] **Task 190:** Device par lockout behavior test karo.
- [x] **Task 191:** Independent trustworthy attestation design karo. *Server-verified external-provider architecture, action/session binding, single-use lifecycle, trusted authorization separation, failure/privacy controls and acceptance matrix documented in docs/INDEPENDENT_ATTESTATION_DESIGN.md. Design only: provider selection, actual independent verification, implementation, security/legal review and rollout remain pending.*
- [x] **Task 192:** Server-side authorization policy design karo. *Role/resource, default-deny, revocation fence, consent, quota aur failure policy docs/AUTH_AND_PROVIDER_DESIGN.md mein; enforcement aur review pending.*

### Phase 28 — Backend integrity metadata

- [ ] **Task 193:** Android integrity reporting integration complete karo.
- [ ] **Task 194:** Actual signed release metadata verify karo.
- [x] **Task 195:** Integrity nonce races live test karo. *Single-node replica par ek integrity challenge ke concurrent checks mein ek successful aur baaki rejected hue; multi-node failover pending. Run #52812995194.*
- [x] **Task 196:** Integrity failover live test karo. *Session-bound integrity challenge consumption ka concurrent race aur pre/post-election replay/untouched checks disposable three-node replica par run hue. Run #52899658549; self-reported metadata attestation nahi hai aur partitions/crash pending.*
- [ ] **Task 197:** Independent attestation policy verify karo.
- [x] **Task 198:** Ensure self-reported metadata alone se access grant na ho. *Real replica + in-process HTTP par matching integrity report attested=false raha, bina session agent deny hua, valid session par agent disabled raha aur revoked session reject hua. Run #52885376407.*

### Phase 29 — Tamper response

- [x] **Task 199:** Tamper-event TTL aur indexes live verify karo. *Tamper indexes ke names, keys/options aur synthetic expired/future event TTL live verify hua; production retention review pending.*
- [x] **Task 200:** Spoofed-report abuse controls review karo. *Internal source/test review aur residual risks docs/INTEGRITY_ABUSE_REVIEW.md mein; metadata attestation nahi hai. Production edge/provider testing aur independent security review alag pending.*
- [x] **Task 201:** Tamper-event privacy aur retention review karo. *Internal source review, data-flow inventory, TTL/backup limits aur open actions docs/INTEGRITY_EVENT_PRIVACY_REVIEW.md mein; production retention verification aur independent privacy/legal review alag pending.*
- [x] **Task 202:** Tamper-report throttling live test karo. *Real single-node Mongo alert buckets par concurrent subject burst, global cap aur artificially aged window recovery test hua; fake mail queue. Run #52904879983; Brevo aur deployment abuse tests pending.*
- [ ] **Task 203:** Brevo owner alert live verify karo.

### Phase 30 — Invalid-app screen

- [ ] **Task 204:** Official app URL verify karo.
- [ ] **Task 205:** Signed release se invalid-app recovery test karo.
- [x] **Task 206:** Invalid-app screen accessibility test karo. *API 35 Compose emulator test par 2x font, scrollable separate actions aur heading semantics verify hue. Run #52938752729; TalkBack, translation aur physical-device review alag pending.*
- [ ] **Task 207:** Process restart ke baad recovery test karo.
- [ ] **Task 208:** OEM aur device UX verify karo.

### Phase 31 — App shell/auth UI

- [x] **Task 209:** Profile editing ke liye durable monotonic revision design karo. *Incarnation, durable revision/CAS, restore/migration aur ABA design docs/PROFILE_WRITE_DESIGN.md mein; implementation/review pending.*
- [ ] **Task 210:** Profile update CAS aur ABA protection implement karo.
- [x] **Task 211:** Ambiguous completion aur retry policy design karo. *Idempotency, operation epoch, uncertain commit/status aur retry design docs/PROFILE_WRITE_DESIGN.md mein; implementation pending.*
- [ ] **Task 212:** Profile update strict collation review karo. *Current user profile read, user/owner guard touch and logout use explicit simple collation; disposable replica tests with case-insensitive defaults passed #53139185548. No profile update exists to review; other predicates, deployment indexes and independent review remain pending.*
- [x] **Task 213:** Supported driver timeout semantics verify karo. *Pinned Motor/PyMongo ke update_one aur find_one_and_update ke timeout behavior ko scripted wire par test kiya; server maxTimeMS client deadline nahi, uncertain writes ka outcome unknown. Actual Mongo timing/failover aur profile implementation pending.*
- [ ] **Task 214:** Profile editing migration aur design review karao.
- [ ] **Task 215:** Profile edit concurrency aur failover replica par test karo.
- [x] **Task 216:** Live authentication aur database integration verify karo. *Synthetic signup, fake-queue OTP verification, profile read, logout/revocation and password login exercised via in-process HTTP and disposable replica Mongo in push #52993414736; two-user isolation and owner rejection passed #52992628530. Deployed TLS, real inbox and production remain pending.*
- [x] **Task 217:** Android profile lifecycle aur privacy test karo. *API 35 emulator synthetic TLS/Compose tests verified explicit loading, clear, pause/disposal, navigation and suppression of late responses, run #52991599890. Secure erasure, process death, screenshots and physical-device privacy remain unproven.*
- [x] **Task 218:** Android role isolation aur accessibility test karo. *Owner/user home navigation, 2x-font headings/controls/live-region semantics passed synthetic emulator #52991599890; owner-token rejection and user isolation passed disposable Mongo HTTP #52992628530. Human TalkBack, translations and physical-device review remain pending.*
- [ ] **Task 219:** Full navigation aur back-stack complete/test karo.
- [ ] **Task 220:** App localization complete/test karo.
- [ ] **Task 221:** TLS/auth/mail end-to-end test karo.
- [ ] **Task 222:** Session recovery UX complete/test karo.
- [ ] **Task 223:** Process death aur rotation behavior test karo.

### Phase 32 — Session interceptor

- [x] **Task 224:** Session interceptor real network par test karo. *API 35 emulator par actual loopback TLS sockets se interceptor response/body test hua; synthetic test CA, real deployment/TLS pin alag pending. Run #52885376407.*
- [x] **Task 225:** Session revocation response handling test karo. *API 35 emulator par SessionClient ne revoked response par credentials clear kiye, session signed out hua, invalid-app lock persist hua; synthetic debug TLS. Run #52885376407.*
- [x] **Task 226:** Malformed response handling test karo. *API 35 emulator par malformed, oversized aur mismatched-status responses ne spurious signal ya credential erase nahi kiya; debug TLS. Run #52885376407.*
- [x] **Task 227:** Concurrent interceptor calls test karo. *API 35 emulator par parallel tagged interceptor requests isolated rahe aur SessionClient queued request ne revocation ke baad credentials reuse nahi kiye. Run #52885376407.*
- [ ] **Task 228:** Invalid-app reporting integration test karo. *Same-client invalid-app lock was hardened; reporting itself remains disconnected and production attestation/release integration pending.*
- [x] **Task 229:** Interceptor lifecycle behavior test karo. *Synthetic TLS API 35 emulator tests cover session restore, invalid-app lock through same-client restore/forget/sign-out, persisted lock on client recreation, injected storage-commit failure aur revocation races; run #52963982417. Actual process death, multi-process, physical-device aur real backend alag pending.*
- [ ] **Task 230:** Server-side authorization integration verify karo.

### Phase 33 — Permission dashboard

- [ ] **Task 231:** Permission status refresh OS versions par test karo. *Overlay app-op simulated-resume refresh aur initial microphone/notification status API 28, 32, 33, 35 emulators par pass (#53135591873); baaki permission transitions, actual Settings flows aur OS/device matrix pending.*
- [ ] **Task 232:** Permission status refresh OEM devices par test karo.
- [ ] **Task 233:** Individual notification channels verify karo. *Synthetic individual channel checks API 28, 32, 33, 35 emulator matrix par pass (#53135591873); real feature-channel Settings changes, end-to-end behavior aur device/OEM verification pending.*
- [x] **Task 234:** Permission explanations verify karo. *API 35 emulator Compose test ne seven permission explanations aur cancel actions verify kiye. Run #52935998081; human usability/legal review alag pending.*
- [ ] **Task 235:** Permission dashboard accessibility verify karo. *Heading, switches aur permission-action semantics 2x font par API 28, 32, 33, 35 emulators par pass (#53135591873); translations, real TalkBack aur independent device review pending.*
- [x] **Task 236:** Settings se return behavior test karo. *API 35 emulator par actual overlay Settings screen khola, app-op shell se badla aur Back par activity resume/status refresh verify hua. Run #52945164544; Settings UI toggle aur OEM/physical-device verification alag pending.*

### Phase 34 — Microphone/notifications

- [x] **Task 237:** Microphone ke liye explicit consent test karo. *API 35 emulator par synthetic UI tests ne permission gates, separate confirmation/cancel, fake self-test service launch aur recognition cancellation check ki. Run #52937904935; actual mic, foreground service aur real-device verification alag pending.*
- [ ] **Task 238:** Permission denial aur permanent denial test karo. *Injected-denial UI test checks settings guidance without starting microphone (#53135193992); real OS dialogs, repeated/permanent denial aur physical-device testing pending.*
- [ ] **Task 239:** Android version-specific permission behavior test karo. *Selected initial permission states, overlay refresh, UI semantics aur synthetic channel cases API 28/32/33/35 par pass (#53135591873); version-specific OS dialogs, services aur remaining versions/devices pending.*
- [ ] **Task 240:** Notification permission behavior test karo. *Initial notification state ke dashboard rendering ka platform comparison API 28/32/33/35 emulators par pass (#53135591873); runtime grant/denial, Settings changes aur device behavior pending.*
- [ ] **Task 241:** Foreground service microphone requirements device par verify karo.

### Phase 35 — Overlay permission

- [x] **Task 242:** Overlay permission grant test karo. *API 35 disposable emulator par app-op allow karke preview start/stop verify kiya. Run #52933599589; real Settings/OEM devices alag pending.*
- [x] **Task 243:** Overlay permission denial test karo. *API 35 disposable emulator par denied app-op ke saath preview unavailable verify kiya. Run #52933599589; real Settings/OEM devices alag pending.*
- [x] **Task 244:** Overlay permission revoke test karo. *API 35 disposable emulator par running preview ki permission revoke karne par preview stop verify hua. Run #52933599589; OEM devices alag pending.*
- [x] **Task 245:** Overlay Settings fallback test karo. *API 35 emulator par injected intent launcher se package-scoped primary, unavailable fallback aur failures test hue. Run #52933832143; actual OEM Settings apps alag pending.*
- [x] **Task 246:** Activity resume par overlay state refresh test karo. *API 35 emulator app-op grant/revoke aur simulated lifecycle return par dashboard refresh verify hua. Run #52933832143; actual OEM Settings return alag pending.*
- [ ] **Task 247:** Overlay OEM behavior verify karo.
- [x] **Task 248:** Overlay security aur accessibility effects review karo. *Internal source/platform-guidance review docs/OVERLAY_RISK_REVIEW.md mein; touch delivery, capture, TalkBack, OEM aur independent security/accessibility review alag pending.*

### Phase 36 — Accessibility

- [x] **Task 249:** Accessibility service binding test karo. *API 35 disposable emulator par setup-only service bind/unbind aur disabled window/gesture capabilities verify hui. Run #52935998081; physical devices aur independent review alag pending.*
- [x] **Task 250:** Accessibility disclosure test karo. *API 35 emulator par disclosure text aur pre-Settings cancellation verify hui. Run #52935998081; independent policy/accessibility review alag pending.*
- [x] **Task 251:** Real window retrieval ke liye scoped consent design karo. *Per-task scoped consent, target validation, revocation aur tests ka design docs/ANDROID_FUTURE_SAFETY_DESIGN.md mein; retrieval disabled.*
- [ ] **Task 252:** Accessibility privacy aur platform policy review karao.
- [ ] **Task 253:** Independent accessibility security review karao.
- [ ] **Task 254:** Independent accessibility device review karao.
- [ ] **Task 255:** Reviews ke baad hi window retrieval implement/enable karo.
- [ ] **Task 256:** Reviews ke baad hi accessibility actions implement/enable karo.

### Phase 37 — Notification listener

- [ ] **Task 257:** One-time OTP listener real device par test karo.
- [x] **Task 258:** Notification listener lifecycle test karo. *API 35 disposable emulator par listener grant/bind aur installed app ki synthetic notification receive ki. Run #52943064601; physical devices, real senders aur OEM lifecycle alag pending.*
- [x] **Task 259:** Notification listener revocation test karo. *API 35 emulator par system listener grant revoke se disconnect aur active local OTP task cancellation verify hua. Run #52943064601; physical-device/OEM revocation alag pending.*
- [x] **Task 260:** Package aur sender identity ambiguity review karo. *Internal source review aur user-facing warning docs/OTP_PACKAGE_SENDER_REVIEW.md mein; sender authenticity assume nahi hoti. Physical-device aur independent review pending.*
- [x] **Task 261:** OTP sensitive-memory privacy review karo. *Internal review mein transient strings, separate wait/result timers, screen exposure aur no-secure-erasure limits documented. docs/OTP_PACKAGE_SENDER_REVIEW.md; independent review/device validation pending.*
- [x] **Task 262:** Automatic agent OTP access aur submit ke liye safety design karo. *OTP safety design defaults to local manual verification, no autonomous access or submission; future approval gates documented.*

### Phase 38 — Screen projection

- [ ] **Task 263:** Android 14 projection consent test karo.
- [ ] **Task 264:** Android 15 projection consent test karo.
- [ ] **Task 265:** Projection foreground lifecycle test karo.
- [ ] **Task 266:** Projection resize behavior test karo.
- [ ] **Task 267:** Projection pause aur stop test karo.
- [ ] **Task 268:** Projection teardown test karo.
- [ ] **Task 269:** Projection aur overlay interaction device par test karo.
- [x] **Task 270:** Future frame capture ke liye privacy design karo. *Future capture consent, minimization, retention aur stop controls docs/ANDROID_FUTURE_SAFETY_DESIGN.md mein; frame capture disabled.*
- [x] **Task 271:** Future capture ke liye secure-window design karo. *Secure/protected-window uncertainty, no bypass aur fail-closed test design docs/ANDROID_FUTURE_SAFETY_DESIGN.md mein; device review pending.*

### Phase 39 — Foreground/OEM

- [ ] **Task 272:** Foreground-service restrictions verify karo.
- [ ] **Task 273:** Foreground notification channels verify karo.
- [ ] **Task 274:** Background aur process-kill behavior test karo.
- [ ] **Task 275:** Optional battery settings behavior test karo.
- [ ] **Task 276:** Vendor-specific foreground behavior test karo.

### Phase 40 — Optional permissions

- [x] **Task 277:** Future optional permissions ke contextual requests design karo. *Contextual least-privilege permission request aur denial fallback design documented; feature implementations pending.*
- [x] **Task 278:** Contacts aur calls ke least-privilege permissions review karo. *Internal source-manifest review, deferred feature boundaries aur future picker/dialer considerations docs/OPTIONAL_PERMISSION_REVIEW.md mein; merged release, policy aur independent review pending.*
- [x] **Task 279:** Camera aur media permissions review karo. *Internal source-manifest review, picker/URI-scope considerations aur separate projection risk documented; release manifest, device/policy review pending. docs/OPTIONAL_PERMISSION_REVIEW.md.*
- [x] **Task 280:** Calendar aur SMS fallback permissions review karo. *Internal source-manifest review aur user-controlled fallback/policy limitations documented; no fallback implemented or approved. docs/OPTIONAL_PERMISSION_REVIEW.md.*
- [ ] **Task 281:** Permission denial fallback implement karo.
- [ ] **Task 282:** Optional permission revocation handling implement karo.
- [ ] **Task 283:** Optional features ki platform-policy review karao.

### Phase 41 — Overlay service

- [ ] **Task 284:** Overlay WindowManager lifecycle device par test karo.
- [ ] **Task 285:** Overlay Compose lifecycle device par test karo.
- [x] **Task 286:** Overlay close aur timeout test karo. *API 35 emulator par explicit service stop aur actual two-minute timeout test pass hua. Run #52936597090 mein zero skips aur sirf unrelated feedback UI test fail hua; OEM lifecycle testing pending.*
- [x] **Task 287:** Overlay rotation test karo. *API 35 emulator par genie overlay service portrait → landscape → portrait changes ke dauran active rahi; run #53303896275. Actual window geometry, saved position aur physical/OEM matrix alag pending.*
- [x] **Task 288:** Overlay permission revoke test karo. *Running overlay ke liye wahi API 35 app-op revocation/stop instrumentation pass hui. Run #52933599589; physical devices alag pending.*
- [x] **Task 289:** Task removal ke baad overlay behavior test karo. *API 35 emulator par activity se started active overlay, finishAndRemoveTask ke baad stopped report hua. Run #52946636471; OEM/physical-device aur compositor cleanup alag pending.*
- [ ] **Task 290:** Overlay background reliability test karo.

### Phase 42 — Edge handle

- [x] **Task 291:** Edge handle touch target test karo. *API 35 emulator par genie view ka minimum 48dp measured target verify hua; run #53303896275. Real touch delivery aur OEM usability alag pending.*
- [x] **Task 292:** Edge handle accessibility target test karo. *API 35 emulator par genie view focus/click, description aur move actions/callbacks verify hue; run #53303896275. Human TalkBack aur physical-device review pending.*
- [x] **Task 293:** Edge handle drag test karo (user-requested free positioning replaces edge snap). *API 35 emulator par synthetic MotionEvents aur callbacks ne drag/released position exercise ki; run #53303896275. Actual WindowManager touch/insets aur OEM gestures alag pending; automatic edge snap intentionally removed.*
- [ ] **Task 294:** Edge handle gestures aur OEM behavior test karo.
- [ ] **Task 295:** Edge handle ko real wake/task state se connect karo.

### Phase 43 — Edge tuck

- [ ] **Task 296:** Edge tuck insets verify karo.
- [ ] **Task 297:** Edge tuck foldables par verify karo.
- [ ] **Task 298:** Gesture conflicts test karo.
- [ ] **Task 299:** Portrait aur landscape position persistence test karo.
- [ ] **Task 300:** Rotation aur device accessibility test karo.

### Phase 44 — Glow border

- [ ] **Task 301:** Glow border ko real voice state se integrate karo.
- [ ] **Task 302:** Glow touch-through aur obscuring behavior test karo.
- [ ] **Task 303:** Glow compositor aur capture safety verify karo.
- [ ] **Task 304:** Glow border OEM devices par test karo.

### Phase 45 — Avatar states

- [ ] **Task 305:** Avatar ko real voice states se connect karo.
- [ ] **Task 306:** Avatar ko task states se connect karo.
- [ ] **Task 307:** Avatar ko OTP state se connect karo.
- [ ] **Task 308:** Avatar ko confirmation state se connect karo.
- [ ] **Task 309:** Avatar accessibility aur localization test karo.
- [ ] **Task 310:** Avatar real-device rendering test karo.

### Phase 46 — Status pill

- [ ] **Task 311:** Status pill ko real status feed se connect karo.
- [ ] **Task 312:** Hindi status translations verify karo. *All eight static Hindi preview labels have exact JVM mapping tests in run #52945164544; live status, human language review aur actual assistive technology testing pending.*
- [ ] **Task 313:** English status translations verify karo. *All eight static English preview labels have exact JVM mapping tests in run #52945164544; live status, human language review aur actual assistive technology testing pending.*
- [ ] **Task 314:** Hinglish status translations verify karo. *All eight static Hinglish preview labels have exact JVM mapping tests in run #52945164544; live status, human language review aur actual assistive technology testing pending.*
- [ ] **Task 315:** TalkBack aur live-region behavior test karo. *API 35 emulator par static demo pill ki polite live-region semantics aur language changes pass hue (run #52945164544); actual TalkBack announcements, users aur physical devices pending.*
- [ ] **Task 316:** Status pill device UX verify karo.

### Phase 47 — Quick chat

- [ ] **Task 317:** Quick chat transcript transport implement karo.
- [ ] **Task 318:** Quick chat reply transport implement karo.
- [ ] **Task 319:** Quick chat recognition state integrate karo.
- [ ] **Task 320:** Quick chat assistant state integrate karo.
- [ ] **Task 321:** Quick chat privacy aur stop behavior verify karo.
- [ ] **Task 322:** Quick chat UI real device par test karo.

### Phase 48 — Capture/action safety

- [ ] **Task 323:** Protected actions ko overlay safety se integrate karo.
- [ ] **Task 324:** Screenshot flow ko overlay safety se integrate karo.
- [ ] **Task 325:** Overlay hide barrier real device par verify karo.
- [x] **Task 326:** Secure-window aur occlusion behavior review karo. *Internal source/platform-guidance review docs/OVERLAY_RISK_REVIEW.md mein; app currently does not establish secure-window or overlay-hiding guarantees. Implementation, device/compositor tests aur independent review alag pending.*
- [ ] **Task 327:** Compositor aur touch behavior independent device review se verify karo.

### Phase 49 — Sounds/haptics

- [ ] **Task 328:** Task events ko feedback se connect karo.
- [ ] **Task 329:** Wake events ko feedback se connect karo.
- [x] **Task 330:** Sound aur haptic opt-in settings implement karo. *Independent default-off controls, legacy preference reset aur synthetic preference/Compose tests API 35 emulator par pass hue. Run #52936940187; real hardware/DND behavior alag pending.*
- [ ] **Task 331:** DND aur ringer behavior test karo. *Local ringer gate ke JVM decision tests add hue; actual OS DND/ringer aur hardware test pending.*
- [ ] **Task 332:** Volume behavior test karo. *Zero-volume sound gate ke JVM decision tests add hue; actual stream/device volume test pending.*
- [ ] **Task 333:** Feedback accessibility real device par test karo.

### Phase 50 — Emergency stop

- [ ] **Task 334:** Wake jobs ko cancellation registry se integrate karo.
- [ ] **Task 335:** Voice jobs ko cancellation registry se integrate karo. *Code progress: Calculator-answer speech aur one-shot recognition ke liye cooperative stop hooks source mein hain; general voice jobs aur real-device reliability pending hai.*
- [ ] **Task 336:** Automation jobs ko cancellation registry se integrate karo.
- [ ] **Task 337:** Network jobs ko cancellation registry se integrate karo.
- [x] **Task 338:** Emergency-stop races test karo. *Concurrent registry registration/stop JVM tests aur 8 concurrent EmergencyStop calls, callback-once aur injected service-stop failure checks API 35 emulator par pass hue. Run #52936940187; real in-flight actions/device reliability alag pending.*
- [ ] **Task 339:** In-flight actions ke stop behavior verify karo.
- [ ] **Task 340:** User-visible stop reliability verify karo.
- [x] **Task 341:** Shake shortcut ke OS restrictions review karo. *Internal Android documentation/source review: docs/STOP_SHORTCUT_PLATFORM_REVIEW.md. No background shake or global shortcut claimed; physical-device, accessibility and policy validation remain pending.*
- [x] **Task 342:** Global shortcut ke OS restrictions review karo. *Internal Android documentation/source review: docs/STOP_SHORTCUT_PLATFORM_REVIEW.md. No background shake or global shortcut claimed; physical-device, accessibility and policy validation remain pending.*
- [x] **Task 343:** Supported shortcut behavior implement aur test karo. *Opt-in foreground double-volume-down, disabled default aur pause reset ko synthetic activity key events aur cancellation callback se API 35 emulator par test kiya. Run #52943064601; actual hardware/OEM routing alag pending, global shortcut nahi.*

### Phase 51 — Wake service

- [x] **Task 344:** Continuous opt-in wake service design karo. *Opt-in wake lifecycle, privacy, foreground controls aur test requirements design documented; service/model disabled.*
- [ ] **Task 345:** Continuous wake service implement karo.
- [ ] **Task 346:** Microphone foreground lifecycle validate karo.
- [ ] **Task 347:** Wake microphone permission aur privacy validate karo.
- [ ] **Task 348:** Wake interruptions validate karo.
- [ ] **Task 349:** Wake battery use aur device behavior test karo.

### Phase 52 — Wake model

- [ ] **Task 350:** Hey/Hye/Hi/Hai/Aye Firangi coverage ke liye offline keyword model choose ya train karo.
- [ ] **Task 351:** Keyword model ko app mein integrate karo.
- [ ] **Task 352:** Wake library license review karo.
- [ ] **Task 353:** Wake model aur training-data licenses review karo.
- [ ] **Task 354:** Wake accuracy test karo.
- [ ] **Task 355:** False-wake rate test karo.
- [ ] **Task 356:** Wake resource use device par test karo.

### Phase 53 — Wake settings

- [ ] **Task 357:** Sensitivity ko real detector se connect karo.
- [ ] **Task 358:** Wake variants ko real detector se connect karo.
- [ ] **Task 359:** Debounce ko real detector se connect karo.
- [ ] **Task 360:** Cooldown ko real detector se connect karo.
- [ ] **Task 361:** Wake preference migration verify karo. *Synthetic sensitivity-only preferences, safe defaults aur new config persistence ka emulator test add hua; hosted result, actual old-APK migration aur real-device upgrade pending.*
- [ ] **Task 362:** Wake user controls aur device settings behavior test karo.

### Phase 54 — Audio interruption

- [ ] **Task 363:** Phone calls ke dauran microphone interruption handle karo.
- [ ] **Task 364:** Other recordings ke dauran interruption handle karo.
- [ ] **Task 365:** Microphone mute behavior handle karo.
- [ ] **Task 366:** Audio focus policy implement karo.
- [ ] **Task 367:** Background restriction behavior implement karo.
- [ ] **Task 368:** Pause/resume policy implement karo.
- [ ] **Task 369:** Audio interruption policy OEM devices par test karo.

### Phase 55 — VAD

- [ ] **Task 370:** Real VAD choose karo.
- [ ] **Task 371:** Speech endpointing choose karo.
- [ ] **Task 372:** VAD integrate karo.
- [ ] **Task 373:** VAD calibrate karo.
- [ ] **Task 374:** Noisy real-audio tests chalao.
- [ ] **Task 375:** Quiet real-audio tests chalao.

### Phase 56 — Recognition

- [ ] **Task 376:** Hindi speech recognition models verify karo.
- [ ] **Task 377:** English speech recognition models verify karo.
- [ ] **Task 378:** Hinglish speech recognition models verify karo.
- [ ] **Task 379:** On-device recognition availability verify karo. *API 35 emulator UI test checks unavailable recognizer fails closed without backend fallback (#53079377067); actual provider availability, installed language models and physical-device behavior remain pending.*
- [ ] **Task 380:** Recognition provider data aur network privacy review karo. *Internal source/API review docs/SPEECH_PROVIDER_REVIEW.md mein; actual provider identity, terms, network traffic aur independent privacy review pending.*
- [ ] **Task 381:** Recognition accuracy evaluate karo.
- [ ] **Task 382:** Recognition timeout aur cancellation test karo. *Isolated Kotlin fake checks for timeout, cancellation and stale results passed in hosted run #53079377067; fake Android APIs are not a real recognition provider or physical-device lifecycle test.*
- [ ] **Task 383:** Transcript-to-command safety validate karo. *Fake-recognition emulator test checks separate review/confirmation and stale-stop rejection (#53071142417); recognizer accuracy, provider/device behavior and independent safety validation remain pending.*
- [ ] **Task 384:** Optional backend recognition fallback decide aur safely implement karo. *Current preview intentionally has no backend fallback; unavailable-recognizer UI test fails closed on API 35 emulator (#53079377067). Any future fallback requires a separate privacy/consent design and actual provider verification.*

### Phase 57 — TTS

- [ ] **Task 385:** General response TTS playback complete karo. *Code progress: Calculator answer ke liye opt-in TTS source add hua; general assistant responses aur device tests abhi pending hain.*
- [ ] **Task 386:** Hindi voice selection implement/test karo. *Code progress: Calculator speech source Hindi voice request karta hai; actual voice availability aur tests pending hain.*
- [ ] **Task 387:** English voice selection implement/test karo. *Code progress: Calculator speech source English voice request karta hai; actual voice availability aur tests pending hain.*
- [ ] **Task 388:** Indian number formatting verify karo. *Catalog integer-price grouping matches Android ICU on 1,010 boundary/random values in API 35 emulator run #52991372194; TTS number pronunciation remains pending.*
- [ ] **Task 389:** Rupee formatting verify karo. *Whole-rupee catalog display uses Indian grouping without conversion or rounding; synthetic TLS UI and ICU emulator tests passed #52991372194. Rupee speech/provider verification pending.*
- [ ] **Task 390:** Math speech formatting verify karo. *Code progress: Calculator-shaped answer ke liye bounded speech-text source add hua; pronunciation aur math formatting verification pending hai.*
- [ ] **Task 391:** TTS provider privacy aur offline behavior verify karo. *Source/API review docs/SPEECH_PROVIDER_REVIEW.md mein; provider-reported offline voice is not verified network isolation. Actual providers, network behavior aur devices pending.*
- [ ] **Task 392:** TTS real device par test karo.

### Phase 58 — Barge-in

- [ ] **Task 393:** Spoken Stop interruption implement karo.
- [ ] **Task 394:** Spoken Ruko interruption implement karo.
- [ ] **Task 395:** Wake-word barge-in implement karo.
- [ ] **Task 396:** Barge-in audio-focus handoff implement karo.
- [ ] **Task 397:** Reliable playback stop test karo.
- [ ] **Task 398:** Safe microphone reopen test karo.

### Phase 59 — Wake bridge

- [ ] **Task 399:** Real wake event ko avatar state se connect karo.
- [ ] **Task 400:** Real wake event ko optional chime se connect karo.
- [ ] **Task 401:** Real wake event ko recognition se connect karo.
- [ ] **Task 402:** Real wake event ko task lifecycle se connect karo.
- [ ] **Task 403:** False wake triggers test karo.
- [ ] **Task 404:** Wake consent aur screen-state behavior test karo.
- [ ] **Task 405:** Wake bridge emergency stop test karo.

### Phase 60 — Offline commands

- [ ] **Task 406:** Voice-driven safe commands implement karo. *Code progress: One-shot transcript ko user tap se exact command review mein bhejne ka source add hua; action ke liye alag confirmation hai. Wake/continuous voice aur device testing pending hai.*
- [x] **Task 407:** Supported flashlight command implement/test karo. *Rear torch ke exact English/Hindi commands mein separate confirmation, one-minute off request, screen exit aur emergency-stop cleanup add kiya. Unit fakes aur API 35 emulator par fake flashlight/Compose confirmation tests pass (#53143796428); actual torch hardware, OS/OEM behavior aur physical-device verification abhi pending. Off request fail ho sakti hai; device controls use karein.*
- [x] **Task 408:** Supported app command implement/test karo. *Exact calculator/calendar commands produce only Android app-category requests after explicit confirmation; fake-activity emulator tests cover action/category, no extra data, rejection and no pre-confirm launch (#53071142417). Actual installed handlers, provider behavior and physical devices remain unverified.*
- [x] **Task 409:** Supported timer command implement/test karo. *1–60 minute English/Hindi exact grammar JVM checks, reviewed-duration confirmation and synthetic Android timer intent/skip-UI tests passed #53071142417. Actual clock-app/OS behavior on real devices remains task 414.*
- [ ] **Task 410:** Supported settings command implement/test karo. *Progress: #53071142417 checked exact settings intents and fake-recognition/manual review; #53076419688 additionally opened the actual general Settings activity on an API 35 emulator. An exploratory nine-handler emulator test passed its own case in #53244154040 but disrupted a following UI case; cleanup failed in #53245146855 and the unreliable fixture was removed. Reliable full-handler coverage, actual recognition provider and physical-device validation remain pending.*
- [x] **Task 411:** Command-specific explicit confirmation verify karo. *API 35 Compose emulator tests with fake recognition and intercepted intents checked consent, explicit transcript review, exact visible action/duration, separate confirm, cancel/edit, background and stale-stop rejection. Run #53071142417. Actual provider accuracy and physical-device UX remain pending.*
- [ ] **Task 412:** Command permission fallback implement/test karo. *Progress: intercepted emulator requests report synthetic SecurityException/ActivityNotFoundException without claiming success (#53071142417); real OS denial, handler permissions and device fallback remain pending.*
- [ ] **Task 413:** Command localization complete karo. *Code progress: Hindi typed settings, flashlight aur 1–60 minute timer aliases add kiye; latest aliases/test source unverified, complete localization, real recognition aur independent review baaki hai.*
- [ ] **Task 414:** Timer OS aur clock-app behavior real device par verify karo.

### Phase 61 — Gemini gateway

- [ ] **Task 415:** Gemini model availability verify karo.
- [ ] **Task 416:** Gemini API behavior verify karo.
- [ ] **Task 417:** Server credentials securely configure karo.
- [ ] **Task 418:** Provider privacy terms verify karo.
- [ ] **Task 419:** Restricted live staging calls test karo.
- [x] **Task 420:** Provider timeouts aur errors test karo. *Disconnected gateway aur real pinned SDK ke saath synthetic loopback HTTP par 400/401/403/429/500/503, stalled reply, valid aur malformed/incomplete replies test hue; one request per attempt aur generic error verified. Actual Gemini behavior, charges, production network aur live staging alag pending; agent routes disabled.*
- [ ] **Task 421:** Provider budget verify karo.

### Phase 62 — API key pool

- [x] **Task 422:** API key pool cross-worker coordination design karo. *Cross-worker provider key coordination, reservations, fencing, uncertain outcomes aur limits design docs/AUTH_AND_PROVIDER_DESIGN.md mein; implementation pending.*
- [ ] **Task 423:** API key pool distributed coordination test karo.
- [ ] **Task 424:** Durable provider cooldown implement/test karo.
- [ ] **Task 425:** Provider-project quotas handle karo.
- [ ] **Task 426:** Key rotation aur recovery design/test karo.
- [ ] **Task 427:** Key pool concurrency aur failover test karo.

### Phase 63 — Prompts

- [ ] **Task 428:** Prompt language aur identity evaluate karo. *Fixed prompt language/identity and synthetic JSON serialization reviewed in docs/PROMPT_BOUNDARY_REVIEW.md; real-model language/identity evaluation pending.*
- [ ] **Task 429:** Untrusted input separation evaluate karo. *Source and synthetic serialization review docs/PROMPT_BOUNDARY_REVIEW.md mein; model instruction separation aur independent security assessment pending.*
- [ ] **Task 430:** Prompt task context evaluate karo. *Synthetic task/observation JSON boundaries reviewed; real model context evaluation and verified task state integration pending. See docs/PROMPT_BOUNDARY_REVIEW.md.*
- [ ] **Task 431:** Prompt-injection controls evaluate karo. *Synthetic serialization tests and source review only; no prompt-injection resistance proof or independent evaluation. See docs/PROMPT_BOUNDARY_REVIEW.md.*
- [ ] **Task 432:** Prompt sensitive-data controls evaluate karo. *Builder does not redact synthetic sensitive markers; real privacy controls, provider handling and independent review pending. See docs/PROMPT_BOUNDARY_REVIEW.md.*
- [ ] **Task 433:** Prompt output ko authorization se independent rakho.

### Phase 64 — Action schema

- [ ] **Task 434:** Action proposal server validation integrate karo.
- [ ] **Task 435:** Action proposal client validation integrate karo.
- [ ] **Task 436:** Action allowlists integrate karo.
- [ ] **Task 437:** Action grounding integrate karo.
- [ ] **Task 438:** Action authorization integrate karo.
- [ ] **Task 439:** Action freshness checks integrate karo.
- [ ] **Task 440:** Action-specific explicit confirmations integrate karo.

### Phase 65 — Agent endpoints

- [x] **Task 441:** Agent endpoint ke liye trusted session enforcement complete/test karo. *Both disabled agent routes ne real replica-backed active guard ke saath valid/absent/revoked session checks pass kiye; agent execution, quota aur consent abhi disabled hain. Run #52885376407.*
- [ ] **Task 442:** Agent processing consent design aur verify karo.
- [ ] **Task 443:** Independent agent security policy implement/test karo.
- [ ] **Task 444:** Atomic agent quota reservation implement/test karo.
- [ ] **Task 445:** Agent cost reservation aur reconciliation implement/test karo.
- [ ] **Task 446:** Agent input validation implement/test karo. *Code progress: Disconnected input model mein control/bidi/invalid Unicode checks add hue; active endpoint integration aur complete validation tests pending hain.*
- [ ] **Task 447:** Safe agent execution implement/test karo.
- [x] **Task 448:** Sab prerequisites verify hone tak agent endpoints fail-closed rakho. *Dono agent routes configured synthetic keys aur forged headers ke saath bhi authenticated/rate-limited hone ke baad 503 fail closed rahe; body/provider access nahi hua. Run #52898269827. Future enabling ke liye prerequisites aur independent review abhi pending.*

### Phase 66 — Context

- [ ] **Task 449:** Context ko real consent lifecycle se integrate karo. *Code progress: Disconnected context helper mein matching task withdrawal source add hua; real consent lifecycle aur multi-worker revocation pending hai.*
- [ ] **Task 450:** Context ko verified session lifecycle se integrate karo.
- [ ] **Task 451:** Logout par context cleanup integrate karo. *Code progress: Process-local user cleanup primitive add hua; logout wiring, auth aur distributed cleanup pending hain.*
- [ ] **Task 452:** Session revocation par context cleanup integrate karo. *Code progress: Process-local clear-user helper add hua; real revocation coordination aur stale write prevention pending hain.*
- [ ] **Task 453:** Emergency stop par context cleanup integrate karo. *Code progress: Task-scoped local withdrawal helper add hua; Android emergency-stop integration pending hai.*
- [ ] **Task 454:** Cross-worker context boundaries design/test karo. *Proposed boundary design docs/CONTEXT_CROSS_WORKER_DESIGN.md aur spawned-process isolation test add hue; actual distributed fencing/consent, failover, deletion aur deployment-topology tests pending hain.*
- [x] **Task 455:** Context retention aur privacy review karo. *Internal source-level review docs/CONTEXT_PRIVACY_REVIEW.md mein lazy expiry, snapshots, copies, multi-worker aur revocation limitations documented; actual retention policy, implementation integration aur independent privacy/legal review alag pending.*
- [ ] **Task 456:** Context ko prompts se safely integrate karo.
- [ ] **Task 457:** Durable history policy decide aur implement/test karo.

### Phase 67 — Images

- [ ] **Task 458:** User-consented screen capture implement/test karo.
- [ ] **Task 459:** Image upload safely integrate karo.
- [ ] **Task 460:** Image plan limits server par enforce karo.
- [ ] **Task 461:** Secure crop implement/test karo.
- [ ] **Task 462:** Sensitive image redaction implement/test karo.
- [x] **Task 463:** Android bitmap aur JPEG codec test karo. *Synthetic Android bitmap crop/resize aur JPEG decode API 35 emulator par tested; physical devices/codec matrix pending. Run #52812995194.*
- [ ] **Task 464:** Native image memory behavior test karo.
- [ ] **Task 465:** Image pipeline real devices par test karo.

### Phase 68 — Math/study

- [x] **Task 466:** Calculator Android build verify karo. *Calculator UI ke saath official dev-debug Android build aur JVM tests pass hue; physical device/integration alag pending. Run #52812995194.*
- [ ] **Task 467:** Calculator real device par test karo.
- [x] **Task 468:** Calculator session aur privacy behavior verify karo. *API 35 emulator with synthetic TLS tested explicit submission, minimum request body, clear/pause/late-result suppression, malformed response and revoked session (#53018449787). In-process HTTP with real disposable Mongo checked all five calculations, user-only guard, no-store, revocation and no usage/order records (#53018526505). Deployed TLS, keyboard/provider privacy, secure erasure, physical devices and independent review remain pending.*
- [ ] **Task 469:** Calculator ko agent se safely integrate karo.
- [ ] **Task 470:** Calculator ko TTS se safely integrate karo. *Explicit consent, cancel, background, stale-stop, client-replacement and real-controller preflight checks passed synthetic emulator tests (#53019618591). Actual system engine, network privacy, pronunciation and physical-device safety remain unverified.*
- [x] **Task 471:** Supported calculator operations independently validate karo. *Independent exact-Fraction reference checks cover supported arithmetic, linear equations, percentage, GST aur EMI numeric outputs, seeded cases and rounding; local backend tests passed. This is not external reviewer, tax/legal approval, UI, speech or physical-device evidence; tasks 472–476 remain separate.*
- [ ] **Task 472:** Hindi explanations independently validate karo. *Hindi GST/EMI formula descriptions add ki; arithmetic, linear, percentage, GST aur EMI steps ko independent rational arithmetic se seeded cases par cross-check kiya. Independent human Hindi language/pronunciation review pending hai.*
- [ ] **Task 473:** English explanations independently validate karo. *English GST/EMI formula descriptions add ki; arithmetic, linear, percentage, GST aur EMI steps ko independent rational arithmetic se seeded cases par cross-check kiya. Independent human language/accessibility review pending hai.*
- [x] **Task 474:** Unsupported aur general-question handling test karo. *Authenticated calculator HTTP tests ne English/Hindi general questions, unsupported operators aur invalid schemas reject kiye, input echo aur answer fallback ke bina; fake auth/limiter. Run #52887812065.*
- [ ] **Task 475:** GST accuracy aur disclaimer independently review karo. *Inclusive/exclusive formulas aur rounding explanations add kiye; independent rational tests components reconcile karte hain aur HTTP notice present hai. Professional tax/disclaimer review pending hai.*
- [ ] **Task 476:** EMI accuracy aur disclaimer independently review karo. *Zero-interest aur fixed-rate formula, nominal rate/equal payment/no-fee assumptions add kiye; independent rational tests aur HTTP notice checks pass hain. Professional financial/disclaimer review pending hai.*

### Phase 69 — Recovery

- [ ] **Task 477:** Recovery se pehle fresh screen observation integrate karo. *Code progress: Synthetic recovery protocol mein handoff ke baad fresh caller-reported observation stage add hai; live screen freshness integration pending hai.*
- [ ] **Task 478:** Safe user handoff implement/test karo. *Code progress: Synthetic handoff sequencing add hui; real user handoff, consent aur UI verification pending hain.*
- [ ] **Task 479:** Bounded retries design aur test karo. *Code progress: Synthetic observation/handoff limits add hain; real retry policy, tests aur no-blind-retry integration pending hai.*
- [ ] **Task 480:** Recovery ko real task state se integrate karo. *Code progress: Disconnected simulation hi hai; real task state integration pending hai.*
- [ ] **Task 481:** Recovery ko emergency stop se integrate karo. *Code progress: Simulation mein permanent local stop method hai; real emergency-stop integration pending hai.*

### Phase 70 — Usage/cost

- [ ] **Task 482:** Actual provider usage capture karo.
- [ ] **Task 483:** Unknown provider usage handling implement/test karo.
- [ ] **Task 484:** Pricing version aur currency policy verify karo.
- [x] **Task 485:** Usage writes live MongoDB par test karo. *Disconnected usage-event writer ke real majority MongoDB writes aur stored records hosted single-node replica par tested. Run #52932670666; provider integration aur billing alag pending.*
- [x] **Task 486:** Usage TTL live test karo. *Real TTL monitor ne artificially expired prototype usage event delete aur future event retain kiya. Run #52932670666; 30-day wait, backups aur retention policy verify nahi hue.*
- [x] **Task 487:** Usage failover live test karo. *Disconnected usage prototype ke acknowledged, concurrent duplicate aur reconciled writes ek planned three-node election ke aas-paas tested. Run #52932465992; partitions, crashes, production aur provider usage pending.*
- [x] **Task 488:** Usage event idempotency test karo. *Real single-node replica par 20 identical concurrent usage writes ek record bane aur conflicting payload reject hua; event deletion ke baad deduplication nahi rehti. Run #52932670666; production reconciliation pending.*
- [ ] **Task 489:** Provider cost reconciliation implement/test karo.

### Phase 71 — UI tree

- [ ] **Task 490:** Accessibility tree ki bounded collection implement karo.
- [ ] **Task 491:** Sensitive labels suppress karne ka mechanism implement/test karo. *Code progress: Synthetic labels aur text mein additional bidi control rejection add hui; actual accessibility data suppression/privacy review pending hai.*
- [ ] **Task 492:** App aur window scope enforce karo.
- [ ] **Task 493:** Tree collection privacy aur consent integrate karo.
- [ ] **Task 494:** Stale nodes handle karo. *Code progress: Synthetic recovery mein late observation tickets ignore hote hain; actual node/screen freshness aur device behavior pending hai.*
- [ ] **Task 495:** Accessibility traversal real Android device par test karo.

### Phase 72 — Grounding

- [ ] **Task 496:** Accessibility aur vision coordinates reconcile karo.
- [ ] **Task 497:** Window insets handle karo.
- [ ] **Task 498:** Rotation coordinate transforms test karo.
- [ ] **Task 499:** Occlusion aur ambiguous targets handle karo. *Code progress: Synthetic point preview mein possible non-clickable/disabled overlaps conservative ambiguous hain; real z-order, window aur occlusion handling pending hai.*
- [ ] **Task 500:** User intent independently verify karo.
- [ ] **Task 501:** Target authorization independently verify karo.

### Phase 73 — Action execution

- [ ] **Task 502:** Safe gesture execution implement/test karo.
- [ ] **Task 503:** Safe scroll execution implement/test karo.
- [ ] **Task 504:** Safe navigation execution implement/test karo.
- [ ] **Task 505:** Action settle delays implement/test karo.
- [ ] **Task 506:** Post-action verification implement/test karo. *Partial source: local-command queue next step se pehle user-reported manual check maangti hai; yeh independent verification nahi hai. Actual actions/device tests pending.*
- [ ] **Task 507:** Action-time freshness enforce/test karo. *Partial source: local-command confirmation par Stop epoch aur foreground recheck hota hai; target window/node freshness aur execution race tests pending hain.*
- [ ] **Task 508:** Allowed packages enforce/test karo. *Standalone read-only app identity snapshot source add hua; live window/package enforcement ya allowlist implement nahi hai.*
- [ ] **Task 509:** Action race handling test karo.
- [ ] **Task 510:** Stop aur cancellation safety prove karo.
- [x] **Task 511:** Safety proof se pehle executor disabled rakho. *Accessibility manifest mein window retrieval aur gesture capability disabled; preview executor all action types deny karta hai. Source tests aur Android debug/JVM build run #52898320637 passed; future executor enablement aur safety proof pending.*

### Phase 74 — Text/apps

- [ ] **Task 512:** Unicode text input safely implement/test karo. *Partial: user-authored Unicode text ka explicitly confirmed Android share-sheet handoff source add hua; yeh arbitrary app fields mein typing nahi karta. API 35 injected UI tests pass #53303896275; actual typing aur device review pending.*
- [ ] **Task 513:** Policy-safe text fallback implement karo. *Partial source: explicit text review ke baad user-selected app ko share-sheet handoff; no clipboard, auto-fill ya recipient selection. API 35 injected UI tests pass #53303896275; actual chooser/provider review pending.*
- [ ] **Task 514:** Explicit user-selected app matching implement karo.
- [ ] **Task 515:** PackageManager visibility verify karo.
- [ ] **Task 516:** Selected app package verify karo. *Partial source: manually entered package ka read-only local UID/current-signer snapshot aur recheck add hua; Stop/Clear par snapshot invalidation aur test source add hua; package visibility, independent trust, actual selected/foreground app binding aur tests pending. docs/APP_TARGET_IDENTITY.md.*
- [ ] **Task 517:** Text/app paths mein no-secret logging test karo.

### Phase 75 — Human verification

- [ ] **Task 518:** CAPTCHA ke liye original app/site par manual user handoff implement/test karo.
- [ ] **Task 519:** Accessible alternative ka user handoff support karo.
- [ ] **Task 520:** Human-verification flow mein explicit consent verify karo.
- [ ] **Task 521:** Human-verification flow mein service rules review karo.

### Phase 76 — OTP task

- [ ] **Task 522:** OTP listener package identity limitations real device par validate karo.
- [ ] **Task 523:** OTP sender identity limitations real device par validate karo.
- [ ] **Task 524:** Notification permission scope validate karo.
- [x] **Task 525:** OTP code retention aur privacy review karo. *Internal retention/memory review docs/OTP_PACKAGE_SENDER_REVIEW.md mein waiting/result deadlines, screen exposure aur secure-erasure limits documented; real device aur independent privacy review alag pending.*
- [ ] **Task 526:** OTP lifecycle aur expiry device par test karo.
- [ ] **Task 527:** OTP listener revocation device par test karo.
- [ ] **Task 528:** OTP task mein user verification validate karo.
- [ ] **Task 529:** Timed OTP clear aur stale-timer guard device par test karo.
- [x] **Task 530:** Agent OTP autofill ke liye separate safety design karo. *Separate agent OTP autofill design denies automatic fill/submit by default and requires fresh user decision and review; no implementation.*

### Phase 77 — Recovery/sharing

- [ ] **Task 531:** Browser error handling implement/test karo. *Code progress: Synthetic failed-observation handoff sequencing add hui; real browser error handling pending hai.*
- [ ] **Task 532:** Form error handling implement/test karo. *Code progress: Synthetic failed-observation handoff sequencing add hui; real form error handling pending hai.*
- [x] **Task 533:** User-controlled download flow implement/test karo. *API 35 emulator run #53303896275 mein eight injected UI cases aur ek real fixed-public-HTTPS DownloadManager fetch/cleanup pass hue. Status/removal UI fake tested hai, arbitrary URLs, redirects, integrity, physical devices aur providers verify nahi hue; system request Stop ke baad bhi chal sakti hai. See docs/USER_DOWNLOAD.md.*
- [x] **Task 534:** User-controlled share flow implement/test karo. *Ek openable file user select karta hai aur separate confirmation ke baad Android share sheet request hoti hai; synthetic Compose tests cancel, stale selection, stop, denied permission aur failure cover karte hain (#53151657465). Actual picker/chooser, recipient apps aur physical devices unverified; delivery ya recipient identity guarantee nahi. See docs/USER_FILE_SHARE.md.*
- [x] **Task 535:** Shared URI scope test karo. *API 35 emulator par separate test APK receiver ne selected synthetic URI read kiya; sibling URI aur write access deny hue. Single read-only URI intent/clip flags bhi inspect hue (#53151657465). Actual share-sheet routing, third-party providers, long-lived grants aur physical devices pending. See docs/USER_FILE_SHARE.md.*
- [ ] **Task 536:** Recipient confirmation test karo. *User Android share sheet mein app select karta hai; destination ke andar real recipient ki confirmation/identity app verify nahi karta, aur actual chooser/recipient behavior test nahi hua.*
- [ ] **Task 537:** Shared file privacy aur permissions test karo. *Single synthetic selected-URI read grant aur sibling/write denial API 35 emulator par test hua (#53151657465); real picker/chooser, third-party providers, long-lived access, physical devices aur independent privacy review pending.*
- [ ] **Task 538:** No-blind-retry behavior test karo. *Share handoff selection single-use hai aur failure par automatic retry nahi karta; download removal now treats uncertain result as unconfirmed without automatic replay, but this follow-up source is untested and broader real task recovery integration pending hai. Code progress: Synthetic protocol automatic retry nahi karta aur fresh observation maangta hai; actual no-blind-retry tests pending hain.*

### Phase 78 — Task state

- [ ] **Task 539:** Observe stage ko real task/session se integrate karo.
- [ ] **Task 540:** Think stage ko real task/session se integrate karo.
- [ ] **Task 541:** Act stage ko real task/session se integrate karo.
- [ ] **Task 542:** Verify stage ko real task/session se integrate karo.
- [ ] **Task 543:** Task step caps enforce/test karo. *Partial source: reviewed local-command queue mein max five steps; general agent tasks aur verification pending.*
- [ ] **Task 544:** General loop detection implement/test karo.
- [ ] **Task 545:** Task status aur error/abort handling implement karo. *Partial source: local reviewed command queue reports request/uncertainty and clear; general task execution aur post-action verification pending.*
- [ ] **Task 546:** Task lifecycle aur emergency stop integrate/test karo. *Partial source: local queue cancels on pause/dispose or stop epoch and invalidates pending reviews; API 35 fake UI tests pass #53303896275, general task lifecycle aur already-dispatched work cancellation pending.*

### Phase 79 — Risk guard

- [ ] **Task 547:** Payment actions ke liye exact-action user confirmation enforce karo.
- [ ] **Task 548:** Call actions ke liye recipient-bound confirmation enforce karo.
- [ ] **Task 549:** Delete actions ke liye exact-action confirmation enforce karo.
- [ ] **Task 550:** ID aur ambiguous-recipient actions ke liye confirmation enforce karo.
- [ ] **Task 551:** Confirmation expiry test karo.
- [ ] **Task 552:** Confirmation replay aur race handling test karo.
- [ ] **Task 553:** Masked/full ID choice UX test karo. *Emulator par masked/full selector exercised; human usability, translation aur physical-device review pending.* *Code progress: Local tools mein masked/full ID intention ka informational selector aur English/Hindi reminder source add hua; actual ID processing, UX, translation aur device testing pending hain.*
- [ ] **Task 554:** PDF password reminder UX test karo. *Emulator par protected-PDF reminder exercised; human usability aur physical-device review pending.* *Code progress: Local tools mein PDF password status choice aur separate-channel reminder source add hua; actual PDF/password handling aur UX/device validation pending hai.*

### Phase 80 — Documents/privacy

- [ ] **Task 555:** Camera math implement/test karo.
- [ ] **Task 556:** PDF reader implement/test karo. *Partial source: Android PDF-filtered document picker aur user-confirmed external viewer chooser add hua; no in-app reader or translation. Code/tests not yet run; provider, chooser, privacy, accessibility and real-device behavior unverified. See docs/USER_PDF_VIEW.md.*
- [ ] **Task 557:** PDF translator implement/test karo.
- [ ] **Task 558:** User-controlled history implement/test karo. *Partial source: calculator screen permits explicit in-memory saving of up to five answer values only; no other history or persistence. Code and tests unverified.*
- [ ] **Task 559:** History retention aur deletion implement/test karo. *Partial source: temporary calculator answer list has per-item/all clear and clears on pause/dispose; secure erasure, broader history policy and verification remain pending.*
- [ ] **Task 560:** Sensitive-data redaction implement/test karo.
- [ ] **Task 561:** Document privacy controls implement/test karo. *Code progress: Local privacy checklist source recipient, ID aur PDF par informational choices dikhata hai; koi file access, verification, redaction, encryption ya actual sharing control nahi hai.*

### Phase 81 — Quotas

- [ ] **Task 562:** Monthly task quota server par enforce karo.
- [ ] **Task 563:** Model-token quota server par enforce karo.
- [ ] **Task 564:** Step quota server par enforce karo.
- [ ] **Task 565:** Trusted owner quota policy implement karo.
- [ ] **Task 566:** Atomic quota reservations implement/test karo.
- [ ] **Task 567:** Concurrent quota requests test karo.
- [ ] **Task 568:** Unknown provider usage handle karo.
- [ ] **Task 569:** Overrun aur quota reconciliation implement karo.
- [ ] **Task 570:** Exhausted-plan response implement/test karo.

### Phase 82 — Activation codes

- [ ] **Task 571:** High-entropy activation-code issuance implement karo.
- [ ] **Task 572:** Activation code ko verified email se bind karo.
- [ ] **Task 573:** Activation code ko approved order se bind karo.
- [ ] **Task 574:** Activation code expiry enforce karo.
- [ ] **Task 575:** Activation code hashed storage implement karo.
- [ ] **Task 576:** Activation-code key rotation design/test karo.
- [ ] **Task 577:** Activation-code rate limits implement/test karo.
- [ ] **Task 578:** Atomic single-use code consumption implement/test karo.

### Phase 83 — UPI orders

- [x] **Task 579:** Authenticated server-backed plan listing implement karo. *Default-off, rate-limited user `/plans` reads only validated active/public/non-owner plans; synthetic authorized/unauthorized, revoked, malformed BSON and no-store tests passed disposable Mongo push #52985868909. Seed plans stay inactive; purchase and quotas remain disabled. Actual prices, deployment and production review pending; see docs/PLAN_CATALOG.md.*
- [ ] **Task 580:** Order price snapshot implement karo.
- [ ] **Task 581:** UPI QR submission flow implement/test karo.
- [ ] **Task 582:** UTR submission flow implement/test karo.
- [ ] **Task 583:** Duplicate order/UTR controls implement karo.
- [ ] **Task 584:** Payment fraud controls implement karo.
- [ ] **Task 585:** Independent payment reconciliation implement karo.
- [ ] **Task 586:** Owner payment alert implement/test karo.

### Phase 84 — Approval

- [ ] **Task 587:** Approval ke liye fresh owner authentication enforce karo.
- [ ] **Task 588:** Approval ke liye owner authorization enforce karo.
- [ ] **Task 589:** Idempotent transactional approval implement karo.
- [ ] **Task 590:** Idempotent transactional rejection implement karo.
- [ ] **Task 591:** Approved order ke liye code generation implement karo.
- [ ] **Task 592:** Approval durable outbox implement karo.
- [ ] **Task 593:** Invoice delivery implement/test karo.
- [ ] **Task 594:** Activation code delivery implement/test karo.
- [ ] **Task 595:** Approval failure aur recovery test karo.

### Phase 85 — Redemption

- [ ] **Task 596:** Redemption mein verified eligible buyer enforce karo.
- [ ] **Task 597:** Redemption mein exact approved order check karo.
- [ ] **Task 598:** Unused aur unexpired code check karo.
- [ ] **Task 599:** Atomic one-time code consumption implement karo.
- [ ] **Task 600:** Account activation implement karo.
- [ ] **Task 601:** Account extension implement karo.
- [ ] **Task 602:** Redemption par order update implement karo.
- [ ] **Task 603:** Concurrent redemption aur failover test karo.
- [ ] **Task 604:** Redemption confirmation implement/test karo.

### Phase 86 — Plans UI

- [x] **Task 605:** Plans UI ko real server catalog se connect karo. *User can explicitly load authenticated `/plans` separately from examples; response validation, auth headers and revoked-session behavior passed synthetic TLS emulator tests, backend separately passed disposable Mongo. No deployed end-to-end server, checkout or entitlement.*
- [ ] **Task 606:** Account quota UI implement karo.
- [ ] **Task 607:** Account expiry UI implement karo.
- [ ] **Task 608:** UPI aur UTR UI implement karo.
- [ ] **Task 609:** Redemption UI implement karo.
- [ ] **Task 610:** Purchase history UI implement karo.
- [x] **Task 611:** Plans loading aur error states implement karo. *Loading, empty, unavailable, malformed and rate-limit states passed hosted synthetic TLS emulator tests; actual deployment and production UX remain unverified.*
- [ ] **Task 612:** Plans UI accessibility test karo. *Catalog headings, live-region status and enlarged-font semantics passed emulator tests; independent TalkBack/human, localization and physical-device review pending.*

### Phase 87 — Expiry

- [ ] **Task 613:** Synchronous entitlement expiry enforce karo.
- [ ] **Task 614:** Renewal policy define aur implement karo.
- [ ] **Task 615:** Rollover policy define aur implement karo.
- [ ] **Task 616:** Expiry scheduler implement/test karo.
- [ ] **Task 617:** Deduplicated expiry reminders implement karo.
- [ ] **Task 618:** Durable expiry email implement karo.
- [ ] **Task 619:** Expiry concurrency test karo.
- [ ] **Task 620:** Expiry boundary test karo.

### Phase 88 — Owner UI

- [ ] **Task 621:** Owner sign-in ko real Android par validate karo.
- [ ] **Task 622:** Owner sign-in ko live backend par validate karo.
- [ ] **Task 623:** Owner email ko real Brevo par validate karo.
- [ ] **Task 624:** Secure owner session complete/test karo. *Code progress: Android auth shell source pause par password/OTP clear karta hai aur owner confirmation mein password re-entry dikhata hai; secure session aur device/lifecycle tests pending hain.*
- [ ] **Task 625:** Owner logout complete/test karo. *Progress: Single-node replica backend revocation aur API 35 emulator par synthetic TLS owner route/local logout, uncertain 503 aur no replay test hue; real end-to-end/device aur recovery UX pending. Run #52890380706.*
- [ ] **Task 626:** Owner recovery UX complete karo. *Code progress: Owner OTP aur transfer confirmation mein password re-entry aur pause disclosure source add hui; account recovery aur device validation pending hain.*
- [ ] **Task 627:** Admin navigation complete/test karo.

### Phase 89 — Purchase ledger

- [ ] **Task 628:** Authorized buyer/order ledger implement karo.
- [ ] **Task 629:** Ledger pagination implement karo.
- [ ] **Task 630:** Ledger filters implement karo.
- [ ] **Task 631:** UTR/status/date/code ledger fields implement karo.
- [ ] **Task 632:** Owner approval queue implement karo.
- [ ] **Task 633:** Revenue reconciliation implement karo.
- [ ] **Task 634:** Refund reconciliation implement karo.
- [ ] **Task 635:** Tax aur fee reconciliation implement karo.
- [ ] **Task 636:** Actual AI cost accounting integrate karo.
- [ ] **Task 637:** Net metrics ko clearly define aur test karo.

### Phase 90 — Owner controls

- [ ] **Task 638:** Authorized session management implement karo.
- [ ] **Task 639:** Authorized user bans implement karo.
- [ ] **Task 640:** Plan gifts implement karo.
- [ ] **Task 641:** Plan extensions implement karo.
- [ ] **Task 642:** Plan pricing controls implement karo.
- [ ] **Task 643:** Plan quota controls implement karo.
- [ ] **Task 644:** Model management implement karo.
- [x] **Task 645:** Key management aur secret custody design karo. *Secret custody, least privilege, rotation and recovery design docs/AUTH_AND_PROVIDER_DESIGN.md mein; actual custody and rehearsal pending.*
- [ ] **Task 646:** Tamper log controls implement karo.
- [ ] **Task 647:** Announcements implement karo.
- [ ] **Task 648:** Maintenance controls implement karo.
- [ ] **Task 649:** Authorized CSV export implement karo.
- [ ] **Task 650:** Optional owner web panel decide aur implement karo.
- [ ] **Task 651:** Sensitive owner actions ke liye step-up review add karo.
- [ ] **Task 652:** Owner audit logs add karo.
- [ ] **Task 653:** Owner mutations ko race-safe banao.

### Phase 91 — OTA

- [ ] **Task 654:** Trusted release metadata establish karo. *Progress: Backend, Android runtime aur release build mein constrained URL syntax aur tests align kiye; publisher authorization aur trusted metadata pending hain.*
- [ ] **Task 655:** Trusted release repository establish karo. *Progress: Backend aur Android URL syntax checks mein ambiguous paths reject hote hain; official repository ownership/policy establish nahi hui.*
- [ ] **Task 656:** Bounded secure APK download implement karo.
- [ ] **Task 657:** Final APK signer verify karo.
- [ ] **Task 658:** Final APK package verify karo.
- [ ] **Task 659:** Final APK version verify karo.
- [ ] **Task 660:** Final APK hash verify karo.
- [ ] **Task 661:** Downloaded file replacement se protection implement karo.
- [ ] **Task 662:** Anti-rollback protection implement/test karo.
- [ ] **Task 663:** Explicit installation consent implement/test karo.

### Phase 92 — Performance

- [ ] **Task 664:** Real devices par idle memory profile karo.
- [ ] **Task 665:** Foreground memory profile karo.
- [ ] **Task 666:** CPU usage profile karo.
- [ ] **Task 667:** Battery use profile karo.
- [ ] **Task 668:** Thermal behavior profile karo.
- [ ] **Task 669:** Bitmap aur codec resources profile karo.
- [ ] **Task 670:** Projection lifecycle profile karo.
- [ ] **Task 671:** Future wake implementation cleanup separately test karo.
- [ ] **Task 672:** Future ImageReader cleanup separately test karo.
- [ ] **Task 673:** Device resource budgets define aur test karo.

### Phase 93 — OEM

- [ ] **Task 674:** Samsung representative devices par OEM matrix chalao.
- [ ] **Task 675:** Xiaomi/Redmi/POCO/HyperOS devices par OEM matrix chalao.
- [ ] **Task 676:** Oppo aur Realme devices par OEM matrix chalao.
- [ ] **Task 677:** Vivo devices par OEM matrix chalao.
- [ ] **Task 678:** OEM permissions aur notification listener behavior verify karo.
- [ ] **Task 679:** OEM overlay aur projection behavior verify karo.
- [ ] **Task 680:** OEM screen-off aur process-death behavior verify karo.
- [ ] **Task 681:** OEM stop aur battery restrictions verify karo.

### Phase 94 — Security audit

- [x] **Task 682:** Repository content secret scan complete karo. *354 tracked/unignored candidate paths par local detect-secrets scan ki; versioned Gradle wrapper JAR ki printable strings alag scan ki.*
- [x] **Task 683:** Git history secret scan complete karo. *Dono remote branch heads se reachable 6 commits ki 4 unique trees scan ki; Git tags nahi the.*
- [ ] **Task 684:** Build artifacts secret scan complete karo.
- [ ] **Task 685:** Dependency security review karao.
- [ ] **Task 686:** Release signing review karao.
- [ ] **Task 687:** Pin rotation aur official URL review karo.
- [ ] **Task 688:** Session races review karo. *User/owner guard pre-touch replica tests hosted single-node job mein run hue; independent race review aur multi-node behavior pending hai.*
- [ ] **Task 689:** Privacy review karao. *Code progress: Android profile presentation mein hidden direction/control rejection aur value isolation source add hua; compatibility, language aur independent privacy review pending hai.*
- [ ] **Task 690:** Abuse aur fraud review karao.
- [ ] **Task 691:** Independent security audit karao.

### Phase 95 — Backend tests

- [x] **Task 692:** Hosted disposable replica CI result inspect karo. *Hosted replica job ka run aur annotation inspect kiya; job start nahi hua, isliye live replica test pass nahi hua.*
- [x] **Task 693:** Real replica-set backend integration coverage implement/run karo. *Disposable single-node backend integration suite aur three-node planned failover tests hosted par run hue. Runs #52904879983 and #52904797430; billing, sharding, partitions, production aur live provider coverage pending.*
- [ ] **Task 694:** Real Brevo integration coverage implement/run karo.
- [ ] **Task 695:** Provider integration coverage implement/run karo.
- [x] **Task 696:** Authentication races test karo. *Single-node replica par concurrent login, signup verification/resend, reset/login, reset/transfer aur guarded session races test hue; planned election par login/reset/signup bhi test hue. Runs #52904879983 and #52904797430; schedules limited, independent review pending.*
- [x] **Task 697:** Session transfer races test karo. *Single-node disposable replica par concurrent transfer confirmations, logout/transfer race aur reset/transfer race tests run hue; fake mail, limited schedules aur failover alag pending. Run #52899658549.*
- [x] **Task 698:** Integrity races test karo. *Single-node replica par concurrent integrity nonce checks aur disposable three-node planned-election challenge race run hue. Run #52899658549; metadata attestation nahi aur other failure modes pending.*
- [ ] **Task 699:** Approval aur redemption coverage implement/run karo.
- [ ] **Task 700:** Quota coverage implement/run karo.
- [ ] **Task 701:** Owner bypass policy tests implement/run karo.
- [ ] **Task 702:** Billing failover tests implement/run karo.
- [x] **Task 703:** Gemini failure tests implement/run karo. *Disconnected gateway ke mocked provider failures, timeout, no-retry aur cleanup tests implement karke run kiye; live provider verification alag pending hai.*

### Phase 96 — Android tests

- [x] **Task 704:** Official Gradle Android tests chalao. *Hosted run 52800538755 par `:app:testDevDebugUnitTest` passed; device instrumentation Task 706 mein pending hai.*
- [x] **Task 705:** Official JUnit Android tests chalao. *Hosted Gradle dev-debug JVM unit-test task passed in run 52800538755; device-side JUnit/instrumentation alag pending hai.*
- [x] **Task 706:** Android instrumentation tests chalao. *Complete configured debug instrumentation suite API 35 emulator par pass hui with nonempty no-skip XML; physical device tests alag pending. Run #52812995194.*
- [ ] **Task 707:** Wake variants aur debounce real device par test karo.
- [ ] **Task 708:** Signer aur integrity real device par test karo.
- [ ] **Task 709:** Session aur TLS real device par test karo.
- [ ] **Task 710:** OTP real device par test karo.
- [ ] **Task 711:** Accessibility tree bounds real device par test karo.
- [ ] **Task 712:** Action confirmation aur task loops device par test karo.
- [ ] **Task 713:** Stop, privacy aur lifecycle device par test karo. *Code progress: Android profile Unicode/isolation host aur document-checklist lifecycle instrumentation test sources add hue; real privacy, lifecycle aur device tests pending hain.*

### Phase 97 — Legal

- [ ] **Task 714:** Operator aur support contact finalize karo.
- [ ] **Task 715:** Applicable jurisdictions aur age rules review karo.
- [ ] **Task 716:** Accessibility disclosure legal review karao.
- [ ] **Task 717:** Privacy notice counsel se approve karao.
- [ ] **Task 718:** Terms counsel se approve karao.
- [ ] **Task 719:** Actual vendors aur data flows document/review karo. *Code progress: Code-based draft data-flow inventory update hua; actual vendors, regions, contracts aur legal review verify nahi hue.*
- [ ] **Task 720:** Consent aur user rights legal review karao.
- [ ] **Task 721:** Retention aur deletion policy legal review karao.
- [ ] **Task 722:** Support aur refund policy legal review karao.
- [ ] **Task 723:** Incident process legal review karao.

### Phase 98 — CI/release

- [x] **Task 724:** Failed hosted backend CI checks ka root cause investigate karo. *GitHub annotation: recent account payments fail hui hain ya spending limit increase chahiye; job start nahi hua.*
- [x] **Task 725:** Failed hosted MongoDB integration CI check ka root cause investigate karo. *GitHub annotation: recent account payments fail hui hain ya spending limit increase chahiye; job start nahi hua.*
- [x] **Task 726:** GitHub Actions logs access aur inspect karo. *Read-only manual job used `gh run view --job --log` on selected successful prior same-branch synthetic test jobs and emitted only fixed counts. Run #53076419688 inspected #53075573442; raw logs were not disclosed. Earlier direct API download attempts failed; see docs/CI_LOG_INSPECTION.md.*
- [x] **Task 727:** Backend CI ko fix karke rerun karo. *Discriminator validator fix ke baad hosted backend/source job run 52800538755 passed.*
- [x] **Task 728:** MongoDB integration CI ko fix karke rerun karo. *Hosted disposable single-node replica integration job run 52800538755 passed; multi-node failover pending.*
- [x] **Task 729:** MongoDB image digest verify aur pin karo. *CI aur development Compose image digests hosted runner se resolve karke pin kiye; disposable single-node, three-node aur container smoke tests passed. Run #52905602935. Publisher signature/provenance, updates aur production image approval alag pending.*
- [x] **Task 730:** Android test pipeline implement karo. *Manual debug workflow ne JVM tests aur instrumentation APK assembly pass ki; device tests aur complete automated pipeline pending hain.* *Manual debug pipeline ab app/test APK build, JVM tests aur API 35 emulator instrumentation chalati hai; physical-device matrix aur release signing alag pending. Run #52812995194.*
- [ ] **Task 731:** Android build pipeline implement karo. *Manual dev-debug and throwaway prod-flavor test-key build checks passed #53032080622; official production signing, fully pinned toolchain and publish pipeline remain pending.*
- [ ] **Task 732:** Android signing aur publish pipeline implement karo.
- [ ] **Task 733:** Signing custody aur approvals restrict karo.
- [ ] **Task 734:** Toolchain aur dependencies pin karo.
- [ ] **Task 735:** Release provenance establish karo.
- [ ] **Task 736:** Final APK hash record karo.
- [ ] **Task 737:** Final certificate aur DEX hashes record karo.
- [ ] **Task 738:** Release rollback establish/test karo.

### Phase 99 — Deployment

- [ ] **Task 739:** Hosting aur MongoDB deployment choose/configure karo.
- [ ] **Task 740:** Replica-set network permissions configure karo.
- [ ] **Task 741:** Brevo sender verify karo.
- [ ] **Task 742:** Provider terms verify karo.
- [ ] **Task 743:** Actual provider quotas aur cost verify karo.
- [ ] **Task 744:** Deployment monitoring aur alerts configure karo.
- [ ] **Task 745:** Deployment secrets securely manage karo.
- [ ] **Task 746:** Encrypted backups configure karo.
- [ ] **Task 747:** Isolated backup restore drill chalao.
- [ ] **Task 748:** Failover drill chalao.

### Phase 100 — Launch rehearsal

- [ ] **Task 749:** Launch prerequisites aur staging environment verify karo.
- [ ] **Task 750:** Synthetic accounts aur payment sandbox prepare karo.
- [ ] **Task 751:** Staging installation rehearse karo.
- [ ] **Task 752:** Staging signup aur OTP rehearse karo.
- [ ] **Task 753:** Staging session lock aur transfer rehearse karo.
- [ ] **Task 754:** Staging wake aur assistant flow rehearse karo.
- [ ] **Task 755:** Sandbox UPI order rehearse karo.
- [ ] **Task 756:** Owner approval rehearsal karo.
- [ ] **Task 757:** Code delivery aur redemption rehearsal karo.
- [ ] **Task 758:** Ledger aur support rehearsal karo.
- [ ] **Task 759:** Rehearsal failures aur evidence record karo.
- [ ] **Task 760:** Failures fix karke retest record karo.
- [ ] **Task 761:** Legal sign-off record karo.
- [ ] **Task 762:** Security sign-off record karo.
- [ ] **Task 763:** Engineering sign-off record karo.

### Shared blockers aur operational decisions

#### Consent aur privacy

- [ ] **Task 764:** Har sensitive capability ke liye clear in-app disclosure banao.
- [ ] **Task 765:** Har sensitive capability ke liye scoped opt-in implement karo.
- [ ] **Task 766:** User ko permission revoke aur stop control do. *Download screen mein latest request ke liye explicit status aur delete/removal confirmation ka source add hua; verification, other capabilities, OS restrictions aur already-sent work cancellation pending hain.*
- [ ] **Task 767:** Data collection ko minimum rakho.
- [x] **Task 768:** Secure-window behavior review aur test karo. *MainActivity FLAG_SECURE, user notice and internal risk review; API 35 emulator screenshot test uses a synthetic color, an unprotected positive control, restored flag and recreation (#53079377067). Not proof for other windows, external cameras, overlay attacks, OEMs or physical devices; independent review remains separate.*
- [ ] **Task 769:** Data retention policy establish karo.
- [ ] **Task 770:** Data deletion policy implement/test karo.
- [ ] **Task 771:** Independent privacy review karao.
- [ ] **Task 772:** Independent accessibility review karao.

#### Trust boundaries

- [ ] **Task 773:** Account roles ka final decision trusted server par rakho.
- [ ] **Task 774:** User actions ka final authorization trusted server par rakho.
- [ ] **Task 775:** Payment verification ka final decision trusted server par rakho.
- [ ] **Task 776:** Quota decisions trusted server par rakho.
- [ ] **Task 777:** Client flags ko authorization proof na maano.
- [ ] **Task 778:** Synthetic reviews ko payment proof na maano.
- [x] **Task 779:** Reported hashes ko attestation proof na maano. *Integrity response attested=false batata hai, reusable authorization grant nahi banata; HTTP tests aur docs verify karte hain. Future routes ko bhi ye boundary maintain karni hogi. Run #52812995194.*
- [x] **Task 780:** Example calculations ko actual payment ya quota proof na maano. *Current fail-closed agent ignores synthetic favorable quota/payment claims; billing routes absent and disposable Mongo remains without order, activation or usage records, push #52991278792. Static import regression check is not proof about dynamic imports or future billing; actual enforcement remains pending.*

#### Operational decisions

- [ ] **Task 781:** Operator contact choose karo.
- [ ] **Task 782:** Support contact choose karo.
- [ ] **Task 783:** Legal contact choose karo.
- [ ] **Task 784:** Supported countries decide karo.
- [ ] **Task 785:** Supported languages decide karo.
- [ ] **Task 786:** Supported devices decide karo.
- [ ] **Task 787:** Hosting location decide karo.
- [ ] **Task 788:** Data regions decide karo.
- [ ] **Task 789:** Real AI budgets decide karo.
- [ ] **Task 790:** Email sender aur domain choose karo.
- [ ] **Task 791:** Payment reconciliation owner choose karo.
- [ ] **Task 792:** Backup owner choose karo.
- [ ] **Task 793:** Incident aur restore owners choose karo.
- [ ] **Task 794:** MongoDB free-tier limits verify karo.
- [ ] **Task 795:** Gemini input aur output quota caps verify karo.
- [ ] **Task 796:** Gemini current pricing aur privacy terms verify karo.
- [ ] **Task 797:** Hosting costs verify karo.
- [ ] **Task 798:** Domain costs verify karo.
- [ ] **Task 799:** Mailbox costs verify karo.
- [ ] **Task 800:** Provider quota costs verify karo.

#### Release aur security

- [ ] **Task 801:** Signing-key custody establish karo.
- [ ] **Task 802:** Signing-key rotation establish karo.
- [ ] **Task 803:** Official distribution URL establish karo.
- [ ] **Task 804:** Certificate pins independently verify karo.
- [ ] **Task 805:** SPKI pin rotation plan establish karo.
- [ ] **Task 806:** Artifact provenance establish karo.
- [ ] **Task 807:** Secret-scanning policy establish karo.
- [ ] **Task 808:** Dependency aur SBOM policy establish karo.
- [ ] **Task 809:** Production monitoring establish karo.
- [ ] **Task 810:** Security incident response establish karo.
- [ ] **Task 811:** Security rollback procedure establish karo.
- [ ] **Task 812:** Abuse response establish karo.

#### Acceptance

- [ ] **Task 813:** Har implementation ke liye real test evidence record karo.
- [ ] **Task 814:** Har implementation ke liye responsible reviewer record karo.
- [ ] **Task 815:** Live-skipped checks ko pending rakho.
- [ ] **Task 816:** Full Android build evidence record karo.
- [ ] **Task 817:** Live database aur provider evidence record karo.
- [ ] **Task 818:** Paid-flow sandbox evidence record karo.
- [ ] **Task 819:** Signed release evidence record karo.
- [ ] **Task 820:** Launch rehearsal evidence record karo.

### Next 100 request — 12 completed, 88 still pending

- Completed 12 additional tasks with explicit scoped evidence: safe bootstrap preflight and procedure, proxy peer tests, synthetic signup/transfer recovery, integrity/session authorization, Android loopback TLS session handling and concurrency. Hosted [run 52886318915](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52886318915) passed single-node replica with no skips, backend/source, container smoke including proxy flag, and debug Gradle/JVM/API 35 emulator instrumentation.
- Local backend: 875 passed, 54 skipped, 9 warnings; source checks 38 passed. A failing Android test compilation in run 52884589124 was fixed before the passing manual run. An earlier bootstrap test used a database name longer than the new 48-character guard; corrected and passing in subsequent hosted runs.
- 88 requested tasks remain unchecked: many need production/provider choices, multi-node failover, physical devices, implementation or independent review. The localhost TLS certificate and mail are synthetic; designs and debug tests do not certify releases. All 820 task numbers remain stable.

### Latest next 50 request — 28 completed, 22 still pending

- 28 additional numbered tasks completed: live TTL, authentication/session races, legacy BSON and HTTP rate-limit/transfer tests, plus explicitly design-only authorization, privacy, permission, OTP, provider coordination and custody work. Individual task notes distinguish evidence from design; designs do not enable features.
- [Hosted single-node replica run 52879872911](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52879872911) passed all backend/source and no-skip live integration tests. Local backend 858 passed, 49 skipped; 37 source checks, pip check, compileall and diff check passed. The hosted push did not run the Android or container jobs.
- 22 of the requested 50 are not marked complete: remaining work requires implementation or evidence not provided by mocks, a single-node replica or design documents. Failover, real providers, production configuration, physical devices and independent reviews remain separately pending. All 820 task numbers remain stable.

### Next 50 request — 43 completed, 7 still pending

- Verified 43 additional numbered tasks using source/unit evidence and hosted run [52812995194](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52812995194): disposable MongoDB, concurrent session/cleanup/owner tests, Docker Compose/backend image non-root/health, Android debug Gradle and API 35 emulator instrumentation. Every checked task describes its exact scope in the main list.
- User requested 50; only 43 could be fully evidenced in this batch. The other 7 are **not** marked complete merely to reach the requested count. Human usability, real device/OEM, production release/deployment, external provider and multi-node failures remain pending in the list.
- Added live BSON storage roundtrips, first-session guard verification, reset replay/revocation/expired-code checks, role isolation, session expiry/idle boundaries, and cleanup interleavings. Added disposable container smoke and Android emulator workflow with no credentials; tests do not establish production safety.
- Two emulator attempts initially failed because AVD path was inconsistent; diagnostics and explicit AVD directory fixed it, followed by two passing emulator runs. Node 20 action deprecation warning remains. CI logs remain inaccessible from this sandbox except job steps/annotations; no signed APK published. Current local backend run **858 passed, 37 skipped, 9 warnings**; source checks **37 passed**, pip check aur diff check passed; skipped cases live databases require karte hain aur hosted replica par chalaye gaye.

### 30 more tasks — verified database and existing live integration evidence

- Tasks 12–15, 17–20, 33–38, 41–42, 48, 51, 66, 68, 75–76, 80, 83–84, 86, 90–91, 98 aur 100 ka evidence individually main checklist mein record kiya. Test database disposable single-node replica tha; synthetic failure injection aur fake mail queue ko real provider delivery ya production/failover evidence na samjhein.
- New tests live index definitions/unique constraints, incompatible index conflict, nonce expiry/TTL cleanup, integrity nonce concurrency, partial seed failure aur owner-record conflict/repair exercise karte hain. Plan reseed aur immediate resend cooldown checks strengthen hue.
- TTL monitor ke wait se ek purana fake cooldown test module-import time par dependent milkar fail hua; test ko current creation timestamp dekar fix kiya. Runs 52803616081, 52804133474 aur 52804567247 fail hue; final run 52805785559 passed. Test-only diagnostics expose karne wala helper general test details export nahi karta. Hosted logs sandbox mein inaccessible rahe.
- Existing 820 task numbers retain hain; 41 checked aur 779 pending hain. Device tests, production, multi-node failover, provider delivery, release signing aur independent reviews pending hain.

### Hosted verification — successful debug and backend run

- GitHub Actions run [52800538755](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52800538755) on `e29974c`: backend/source checks passed, live disposable single-node MongoDB replica integration passed, and `assembleDevDebug`, `assembleDevDebugAndroidTest`, `testDevDebugUnitTest` passed. It did not execute instrumentation, build/sign a release, publish an APK, or validate multi-node failover.
- Fixed Pydantic discriminator collection failure, Android notification settings compile error, and Compose test compilation imports. Notification shortcut opens only this app's settings after confirmation. Fake checks do not prove actual OS behavior.
- Node 20 action deprecation annotations remain. Sandbox cannot download Actions log archives (EOF), so full logs cannot be inspected here. Device, security, legal, provider and release requirements stay unchecked.

### Verification resumed — local results, hosted rerun pending

- Current worktree par backend: **854 passed, 23 skipped, 9 warnings**; source checks **36 passed**; 19 pure Kotlin/fake host scripts passed. `pip check`, `compileall` aur `git diff --check` passed. In results se real provider, replica failover, Android SDK build, device, legal ya payment verification establish nahi hoti.
- Initial backend collection mein Pydantic discriminator validator error mila; targeted **86 tests passed** after fix, phir full local suite pass hui. Agent routes abhi bhi fail-closed hain.
- Old pushed commit 1373176 ke manually dispatched GitHub run #52797298481 mein jobs start hue; backend test steps exit code 2 se fail hue. Downloadable job logs sandbox access par EOF dete hain, isliye hosted exact failure confirm nahi hai. Current worktree wale hosted checks aur Android debug build abhi run/pending hain.
- 19 host/fake scripts Android OS tests nahi hain. Android platform jar, SDK/device aur local MongoDB replica abhi unavailable hain. Tests ke pass hone par bhi kisi incomplete task ko bina uski full acceptance evidence ke check nahi kiya gaya hai.

### Latest code-only batch — manual Android workflow and flow inventory (unverified)

- **Tasks 706, 713 (partial):** Document checklist ke liye synthetic-choice/lifecycle aur static plans preview ke liye Compose instrumentation test sources add hue. Koi emulator/device, privacy, accessibility ya translation test run nahi hua; real documents aur recipients ka flow abhi nahi hai.
- **Tasks 730, 731 (partial):** Manual-dispatch-only Android debug workflow source add hua: development debug app/test APK assemble aur JVM unit tests ka intended path. Isko trigger ya validate nahi kiya; yeh instrumentation run, signed release, publishing ya device test nahi karta. Debug APK normal debug key se signed ho sakta hai; SDK/JDK availability aur licensing, dependency provenance aur hosted billing blocker pending hain.
- **Task 719 (partial):** Source-based data-flow inventory aur draft disclosure mein calculator-answer TTS aur recognition review path update hua. Actual providers, region, agreements, retention/deletion implementation aur legal/privacy sign-off unknown hain.
- No tests, builds, CI or other verification were run as requested. New workflow and tests are unverified; no task was completed/checked and 50 tasks were not completed.

### Latest code-only batch — release/session boundaries (unverified)

- **Tasks 654, 655 (partial):** Release metadata source now checks a constrained unescaped ASCII GitHub Releases URL shape; it does not authenticate the owner/repository, verify a signer, download an APK, or prevent replacement. Existing published records with previously accepted unsupported URLs may cause `/health` to fail until reviewed/migrated. Official release policy, integrity, signer, installer and TOCTOU protections remain pending.
- **Tasks 688, 693, 696, 697 (partial):** Bounded session-cleanup config validation source and opt-in real-replica user/owner guard interleaving test sources added. No test has run; real session/transfer races, live replica evidence, multi-node failover and independent review remain open.
- **Tasks 689, 713 (partial):** Android profile presentation source rejects selected hidden bidi/C1 control characters and direction-isolates displayed values; some existing names containing such controls may be unavailable in the client. Compatibility, accessibility, localization and actual Android verification remain pending.
- User ke instruction se tests, builds, CI aur verification nahi chalaye; new test cases sirf source hain. All work is unverified; koi task complete/check nahi hua aur requested 50 tasks complete nahi hue.

### Latest code-only batch — document reminders and privacy UX (unverified)

- **Tasks 553, 554, 561 (partial):** Local tools mein English/Hindi informational checklist source add hua, jahan user intended ID version, PDF password status aur self-reported recipient review choose kar sakta hai. Koi real document ya recipient access, redaction, encryption, password handling, sharing ya verification nahi hai. Choice aur language pause par clear karne ke lifecycle hooks hain; secure erasure ka claim nahi hai. Translation, accessibility aur device tests pending hain.
- **Task 468 (partial):** Profile aur calculator screens ke source mein in-flight request ke dauran Clear/Back available hain; epoch guard late visible response suppress karne ke liye hai. Server request undo/cancel hona guaranteed nahi hai; lifecycle/network race tests pending hain.
- **Task 612 (partial):** Static, non-transactional plan examples mein Hindi source aur accessibility heading semantics add hue; real catalog aur accessibility testing pending hain.
- **Tasks 624, 626 (partial):** Auth shell pause/disposal par password/OTP clear karne ka source add karta hai; owner/transfer confirmation re-entry field aur request-completion disclosure diye gaye hain. Yeh secure erasure, verified session, recovery ya Android lifecycle test nahi hai.
- New host aur source **test files** likhe gaye; user ke kehne par is batch mein tests, builds, CI ya verification nahi chalaye. Sab changes unverified hain, koi task complete/check nahi hua aur requested 50 tasks complete nahi hue.

### New code-only batch — verification deferred

- **Tasks 449, 451–455 (partial):** Disconnected context primitive mein task-specific local withdrawal, per-user local cleanup, explicit local expiry helper aur text Unicode boundary source add hua; automatic expiry scheduler nahi hai. Real consent/session/logout/emergency-stop wiring, distributed cleanup, stale-session writes, secure erasure aur privacy review abhi missing hain. Local calls ki return values global deletion ya authorization ka proof nahi hain.
- **Tasks 477–481, 494, 531, 532, 538 (partial):** Synthetic recovery state machine mein bounded observation/handoff counts, stale local sequence rejection, handoff ke baad fresh caller-reported observation aur local stop source add hai. Sequences predictable hain aur consent, trustworthy screen freshness, real retry prevention ya authorization nahi hain; koi live action, browser ya task integration nahi hai.
- **Tasks 491, 499, 512 (partial):** Synthetic tree/text preview mein extra bidi controls aur possible overlapping unrelated nodes ka conservative rejection add hua. Actual accessibility collection, trusted z-order/occlusion aur text injection abhi implemented nahi hain; preview executor disabled hai.
- New Python aur Kotlin **test sources** likhe gaye, magar user ke instruction se is batch mein tests, builds, CI aur verification nahi chalaye. Ye source changes unverified hain; koi task complete/check nahi kiya gaya aur 50 tasks complete nahi hue. Earlier verification numbers in changes par apply nahi hote.

### Current code-only batch — verification deferred

- **Tasks 385–387, 390, 468, 470 (partial):** Manual calculator ke source mein result ke liye explicit-confirmation speech path add hua. Sirf bounded calculator-shaped answer system TTS ko diya jata hai; status/output ke liye polite accessibility live-region source add hai. Stop, pause, input change, emergency-stop epoch aur timeout ke best-effort hooks hain. Provider ko answer milta hai aur nearby log sun sakte hain; offline-marked voice network/privacy guarantee nahi hai. Yeh general assistant TTS ya verified device feature nahi hai.
- **Tasks 383, 406, 411 (partial):** User ab source mein one-shot recognition transcript ko explicitly exact command review mein bhej sakta hai; uske baad alag action confirmation zaroori hai. Recognition result khud koi action nahi chalata. Oversized, malformed, control/bidi text reject hota hai; voice recognition galat sun sakta hai. Wake bridge, OS/provider behavior, stop races aur real-device safety verification pending hain.
- **Tasks 429, 431, 432 (partial):** Disconnected agent request/response models mein unsafe Unicode/control aur bidi markers reject karne ka source add hai. Ye redaction, prompt-injection protection, consent ya authorization nahi hai; agent routes fail-closed hain.
- Calculator speech ke fake-controller source aur recognition/source-contract cases samet new Python aur Kotlin test **source** likha gaya; user ke kehne par is batch mein tests, CI, Android build ya verification nahi chalaye. Naya code unverified hai; is batch mein koi task complete/check nahi kiya aur requested 50 tasks complete nahi hue. Previous test numbers sirf pehle ke code ke liye hain.

### Latest code-only batch — verification deferred

- **Tasks 409, 410, 413 (partial):** Typed local-command source mein accessibility, notification, location, airplane mode aur general device settings ke exact phrases aur explicit-confirmation intents add hue. Hindi numeric timer phrases bhi source mein add hain; mixed numeral scripts reject hote hain. Ye settings kholne ki requests hain, settings toggle nahi karte. Real voice recognition/command bridge, complete localization, Android OS behavior, clock-app behavior aur device verification abhi pending hain.
- **Tasks 472, 473, 475, 476 (partial):** Calculator source mein bounded intermediate arithmetic steps aur Hindi/English linear, percentage, GST/EMI explanatory lines add kiye. GST/EMI estimates hain, financial/tax advice nahi. Independent accuracy, localization aur disclaimer review pending hai.
- Kotlin host/fake aur Python test **source** bhi add/update kiya gaya, lekin user ke instruction ke mutabik is batch mein test, build, CI, lint ya validation **run nahi kiye**. New code unverified hai; previous test results nayi changes ke proof nahi hain. Is batch mein koi task complete/check nahi hua; requested 50 tasks complete nahi hue.

### Latest completed-task evidence aur remaining limitations

- **Tasks 11, 692, 724, 725:** PR #2 run [52745125633](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52745125633) ke `tests` aur `mongo-integration` job annotations kehte hain ki recent account payments fail hui hain **ya** spending limit increase chahiye. Steps shuru nahi hue. Exact condition confirm karne ke liye account owner GitHub **Billing & plans** dekhe; credentials chat/repository mein share na karein. Actual logs inaccessible the (Task 726); fixes aur hosted reruns abhi pending hain (Tasks 727–728).
- **Tasks 682–683:** `detect-secrets` 1.5.0 ko `--no-verify` ke saath current 354 tracked/unignored paths aur Git ke dono remote branch heads se reachable 6 commits ki 4 unique trees par chalaya. No remote tags dikhe. Current scan mein 22 findings 14 test files mein the; ye test fixture/synthetic-data contexts mein dikhte hain, lekin credential owner ko kisi bhi ambiguous value ki separately verification karni chahiye. Versioned Gradle wrapper JAR ke 33 entries ki extracted printable strings bhi scan ki gayi; koi finding nahi. Tool ka result **secret absence ka proof nahi**: detector filters, non-printable/binary contents, ignored local files, inaccessible refs, build artifacts aur false negatives alag limitations hain. Build-artifact scan aur independent audit pending hain (Tasks 684, 691); possible exposed real credentials ko revoke/rotate karna hoga.
- **Task 703:** Mocked provider status 400/401/403/429/500/503, timeout/cancellation, invalid response, no-retry aur SDK cleanup tests pass hue. Ye live Gemini availability ya provider behavior ki verification nahi hai; live provider tests pending hain.
- **50-task request:** Is batch mein 7 tasks complete hue; baaki requested 43 ko complete mark nahi kiya. Live replica/device/provider access, billing aur independent reviews wali requirements abhi pending hain.

---

## Original consolidated phase summary — historical baseline

Neeche purana phase-wise consolidated summary aur uske baad historical progress record preserve kiye gaye hain. Sirf upar numbered checklist current task tracker hai; neeche ke purane checkbox/status/test results ko aaj ki completion ya current CI status na samjho.

<details>
<summary>Original consolidated phase summary (reference)</summary>

### Original consolidated checklist (archived)

**Latest partial progress:** Bounded auth/integrity JSON aur calculator intake ab `1e999` jaise valid JSON numbers ko reject karte hain agar Python float infinity ban jaaye; finite-float aur nested/HTTP regression tests add hain. Disconnected context-memory prototype mein task retention original token/session deadline se cap hai, refreshed principal us task ko extend nahi karta, aur wall/monotonic clock cases test hue; cleanup abhi lazy hai aur revocation/integration nahi hui. Signup verification/resend ke eligible-user queries mein scalar BSON-type guards add hue, taaki malformed array/incorrect-type fields normal account flags jaise match na hon; verification ke final user update par bhi wahi guards hain. Valid missing-generation legacy aur initial cooldown cases ke fake tests pass hain. Actual Motor + scripted-wire tests signup transaction commands aur health/integrity grouped reads cover karte hain; Motor Future ko `TaskGroup` coroutine wrapper se await karne ki compatibility fix hui. Scripted replies real MongoDB query/transaction/failover execute nahi karte; live legacy/BSON/replica verification abhi pending hai. Signed-in users ke liye experimental read-only account profile endpoint aur explicitly loaded Android screen source add hue: current-session recheck, alag rate limit, minimal fields aur pause par UI clearing. Editing/deletion/admin features add nahi hue. Fake DB/HTTP aur Kotlin presentation checks pass hain; live replica-set aur Android build/device/privacy verification pending hain. Calculator ke signed equations aur EMI rounding fix, aur auth/integrity request bounds pehle add hue. Disposable replica CI job configured hai, lekin Docker unavailable hone se hosted/container run abhi nahi hua. Latest local verification: backend 765 passed / 17 skipped (including live MongoDB tests), source checks 31 passed; selected Kotlin host/fake checks and non-Compose compile-only checks passed, `pip check`, Python compile aur `git diff --check` passed; 9 backend warnings hain. Mock/host/local tests ko real replica-set, Android/device, provider, localization ya financial approval na samjho. Details: [user profile](docs/USER_PROFILE.md), [math contract](docs/MATH_TOOL.md), [request bounds](docs/REQUEST_BOUNDS.md), [CI status](docs/TEST_AND_RELEASE_STATUS.md). Incomplete phases neeche pending hi hain.

**Status:** 100 phases review ho chuke hain, lekin product complete ya launch-ready **nahi** hai. Neeche har phase ka abhi ka pending kaam ek jagah diya hai. Kuch code sirf prototype, local test, mock ya draft hai—use completed feature mat samjho. Neeche ke purane phase-wise progress sections historical record hain; agar unmein purani baat ho to current consolidated checklist aur code ko dekhein.

**Priority/dependency:** pehle Android build + isolated backend/MongoDB + authentication verify karo; phir consent/security/quota safeguards; phir voice/assistant aur safe automation; uske baad billing/owner workflows; sabse last signed release, deployment aur launch rehearsal. Kuch tasks parallel ho sakte hain. Jab tak blockers close nahi hote, real accounts, personal data, secrets ya payments use na karo.

### 01–10: Foundation, database aur email

- **Phase 01 — Repository:** Docker Compose configuration aur local MongoDB startup verify karo; scaffold aur ignore rules ko actual release/deployment environment ke saath check karo.
- **Phase 02 — Backend foundation:** Shutdown ab initialized services ko earlier close failure ke baad bhi close karne ki koshish karta hai; fake lifecycle tests add hain. Backend Docker image build/run karo; production configuration, dependency compatibility, non-root startup aur service health ko deployment environment mein verify karo.
- **Phase 03 — MongoDB:** Unexecuted CI job disposable single-node replica set ke liye configured hai; hosted run inspect karo. Isolated live server par collection/index creation, uniqueness, TTL behavior, startup retry aur existing-index conflicts test karo; transaction-backed flows ke liye replica set use karo.
- **Phase 04 — Security foundations:** Live database par nonce expiry, single-use concurrency, race/failover aur configuration/secret rotation verify karo; sensitive endpoints ke liye independent security review karao.
- **Phase 05 — Brevo mail:** Unexpected SMTP/queue failures ab unknown outcome maane jaate hain aur auto-retry nahi hote; fake tests add hain. Sender/domain aur SPF/DKIM configure karke real test inbox delivery, bounce/reject, retry aur uncertain delivery behavior verify karo; durable outbox/recovery abhi pending hai.
- **Phase 06 — Initial seed:** Isolated MongoDB par owner/settings/release seed, rerun/idempotency, partial failure aur conflict recovery test karo; safe owner bootstrap aur credential rotation procedure banao.
- **Phase 07 — Plan seed:** Inactive plan records aur preserve-on-reseed behavior live DB par verify karo; real prices, limits, activation aur owner access policy decide/implement karo. Sample plans quota enforce nahi karte.
- **Phase 08 — Storage models:** Live MongoDB/BSON roundtrip, indexes, sensitive-field handling aur validation ko future repositories/routes ke saath test karo; models khud authorization ya payment enforcement nahi hain.
- **Phase 09 — Rate limiting:** Current auth/integrity JSON-model routes par 16 KiB/5 second bounded intake + duplicate-key, nonfinite JSON (float-overflow notation samet) aur ambiguous framing guards add hain; ye edge limits ya global provider budget nahi hain. Live concurrent MongoDB pipeline/failover aur trusted proxy/IP behavior test karo; har future endpoint, provider-wide send budget, edge abuse controls aur relevant cooldowns cover karo. Existing guards multiple routes par hain, sab future routes par automatic nahi.
- **Phase 10 — Errors/health:** API responses/errors par forced no-store, selected auth/integrity request bounds aur timeout/size/media errors ke generic codes add/test hain; proxy behavior unverified hai. Concurrent health reads Motor Futures ke saath coroutine-wrapped hain; scripted driver reads aur failure/cancellation ke fake tests add hain; live health/read failure, maintenance policy enforcement evidence, proxy/hosting logs aur redaction review karo; monitoring/alerting aur production error handling verify karo.

### 11–20: Signup, sessions aur owner access

- **Phase 11 — Signup:** Isolated DB + Brevo par signup, duplicate/enumeration/timing, abuse, cleanup aur lost/delayed email recovery test karo; reliable delivery implement karo.
- **Phase 12 — Signup verification:** Eligible-account type guards aur actual Motor scripted-wire transaction tests add hain, live DB behavior unverified hai. Replica-set par OTP consume + email verify + first-session transaction, TTL race, failover, duplicate confirmation aur lost-response recovery verify karo.
- **Phase 13 — OTP resend:** Eligible-account/cooldown field type guards aur fake malformed-record tests add hain; live BSON/legacy compatibility verify karo. Concurrent resend/verify, cooldown, shared limits, generation invalidation, provider-wide abuse aur real inbox delivery/recovery test karo.
- **Phase 14 — Login lock:** Live atomic one-session issuance, simultaneous logins, expiry/idle boundary, conflict UX, failover aur recovery test karo.
- **Phase 15 — Session transfer:** Password + email OTP flow, stale/old-token rejection, transfer/logout/reset races, OTP delivery aur lost-response recovery live replica set par test karo.
- **Phase 16 — Active-session guard:** User/owner guards ke actual Motor driver ke saath simulated wire read/touch/error tests add hain; real replica semantics verified nahi. Har future protected route par guard lagao; sensitive writes mein current session/version/account state ko atomic check karo. In-flight work/streams ke rechecks aur pre-auth edge limits design karo.
- **Phase 17 — Logout:** Real logout/transfer/cleanup races aur stale-token rejection test karo; offline/local sign-out aur uncertain server revocation ka recovery UX complete karo. Experimental owner logout mein Motor `update_one` ka unsupported `maxTimeMS` keyword remove kiya; user/owner logout ke actual driver + simulated wire tests add hain. Role-specific Android wiring hai; real replica race/failover aur device tests pending hain.
- **Phase 18 — Password reset:** Replica-set par reset/login/transfer concurrency, replay, session revocation, TTL, failover, rate limiting aur real mail delivery/security review complete karo.
- **Phase 19 — Owner login:** Fresh owner authentication/optional 2FA, actual mail delivery, lockout/recovery, credential/2FA change procedure aur experimental owner logout ko live verify karo.
- **Phase 20 — Cleanup/owner guard:** Idle expiry aur cleanup/touch/login races, multiple workers, indexes/sharding, role isolation aur load/failover live test karo; owner business routes aur atomic authorization pending hain.

### 21–32: Android app, network aur integrity

- **Phase 21 — Android build:** Official JDK 17, Android SDK/NDK, CMake, Gradle dependencies aur emulator/device se dev/prod builds aur unit/instrumentation tests chalao; host Kotlin checks full build nahi hain.
- **Phase 22 — Release configuration:** Merged manifest, branding/translations, backup/restore, R8/resource shrinking, signing aur final APK/device behavior verify karo.
- **Phase 23 — Secure storage:** Android Keystore/encrypted preferences ka device test, key invalidation, process death, backup/restore, upgrade/migration aur storage failure recovery complete karo.
- **Phase 24 — TLS/pinning:** Real HTTPS origin aur independently controlled primary/backup SPKI pins verify karo; wrong host/pin, proxy, redirects, outage, rotation aur emergency recovery device par test karo.
- **Phase 25 — Native scaffold:** NDK/CMake, supported ABIs, JNI loading, R8 packaging aur emulator/real-device behavior test karo; native strings ko secret ya security proof na maano.
- **Phase 26 — Native integrity signals:** Real-device availability aur false positives/negatives review karo; ye mutable client heuristics hain, attestation nahi.
- **Phase 27 — Local integrity guard:** Controlled signer/DEX metadata, split APK policy, release build aur lockout behavior device par verify karo; independent trustworthy attestation/authorization design abhi pending hai.
- **Phase 28 — Backend integrity metadata:** Concurrent release reads ki sibling cancellation ka fake test add hai; Android reporting integration, actual signed release metadata, nonce races/failover aur independent attestation policy verify karo. Self-reported metadata se access grant nahi hona chahiye.
- **Phase 29 — Tamper response:** MongoDB TTL/index, spoofed-report abuse, privacy/retention, throttling aur Brevo owner alert ki live verification aur review karo.
- **Phase 30 — Invalid-app screen:** Real official URL, signed release, accessibility, recovery, process restart aur OEM/device UX test karo; local lockout tamper-proof nahi hai.
- **Phase 31 — App shell/auth UI:** Read-only user account details endpoint aur explicit Android profile screen source add hain; malformed Unicode backend/host presentation checks mein reject hota hai; profile editing abhi disabled hai. Safe editing ke liye durable monotonic revision/CAS (ABA aur ambiguous completion/retry samet), strict collation, supported driver timeout semantics aur migration/design review ke baad real replica concurrency/failover tests karo. Live auth/DB, Android lifecycle/privacy/accessibility aur role checks device par verify karo. Full navigation/back-stack, localization/accessibility, real TLS/auth/mail end-to-end, session recovery aur process/rotation behavior test aur complete karo.
- **Phase 32 — Session interceptor:** Real network/session revocation, malformed responses, concurrent calls, invalid-app reporting, lifecycle aur server-side authorization integration test karo.

### 33–50: Permissions, overlay aur stop controls

- **Phase 33 — Permission dashboard:** OS version/OEM par status refresh, individual notification channels, explanations, accessibility aur Settings return behavior verify karo.
- **Phase 34 — Microphone/notifications:** Explicit consent, denial/permanent denial, Android version differences, notification permissions aur foreground service requirements real device par test karo.
- **Phase 35 — Overlay permission:** Grant/deny/revoke, Settings fallback, activity resume, OEM behavior aur security/accessibility effects verify karo.
- **Phase 36 — Accessibility:** Setup-only service ki binding/disclosure test karo; real window retrieval/actions tabhi implement/enable karo jab scoped consent, privacy, platform policy aur independent security/device review complete ho.
- **Phase 37 — Notification listener:** One-time package-scoped OTP task ka real listener/lifecycle/revoke test, package/sender ambiguity aur sensitive-memory/privacy review karo; automatic agent access/submit abhi nahi hai.
- **Phase 38 — Screen projection:** Android 14/15 consent, foreground lifecycle, resize, pause/stop, teardown aur overlay interaction test karo. Current projection no-frame hai; future capture ke liye explicit privacy/secure-window design chahiye.
- **Phase 39 — Foreground/OEM:** Foreground-service restrictions, channels, app background/process kill, optional battery settings aur vendor-specific behavior validate karo; automatic exemption assume na karo.
- **Phase 40 — Optional permissions:** Contacts/calls/camera/media/calendar/SMS fallback jaise future features ke liye contextual request, least privilege, denial fallback, revocation aur policy review implement karo; abhi features present nahi hain.
- **Phase 41 — Overlay service:** Real WindowManager/Compose lifecycle, close/timeout, rotation, permission revoke, task removal aur background reliability test karo.
- **Phase 42 — Edge handle:** Touch/accessibility target, drag/snap, gestures aur OEM behavior test karo; actual wake/task connection pending hai.
- **Phase 43 — Edge tuck:** Insets, foldables, gesture conflicts, portrait/landscape persistence, rotation aur device accessibility verify karo.
- **Phase 44 — Glow border:** Real voice-state integration, touch-through/obscuring behavior, compositor/capture safety aur OEM tests pending hain; preview passthrough guarantee nahi hai.
- **Phase 45 — Avatar states:** Actual voice/task/OTP/confirmation state wiring, accessibility/localization aur real device rendering complete/test karo.
- **Phase 46 — Status pill:** Real status feed, Hindi/English/Hinglish translations, TalkBack/live-region behavior aur device UX verify karo.
- **Phase 47 — Quick chat:** Actual transcript/reply transport, recognition/assistant state, privacy, stop behavior aur device UI implement/test karo; existing UI preview hai.
- **Phase 48 — Capture/action safety:** Real protected actions/screenshot integration, overlay hide barrier, secure-window/occlusion aur compositor/touch behavior independent device review se verify karo.
- **Phase 49 — Sounds/haptics:** Actual task/wake events se feedback connect karo; opt-in settings, DND, ringer, volume aur accessibility behavior real devices par test karo.
- **Phase 50 — Emergency stop:** Real wake/voice/automation/network jobs ko cancellation registry se integrate karo; races, in-flight actions aur reliable user-visible stop verify karo. Shake/global shortcut abhi implemented nahi; OS restrictions review karo.

### 51–60: Wake word, audio aur local commands

- **Phase 51 — Wake service:** Continuous opt-in wake service design/implement karo; microphone foreground lifecycle, permission/privacy, interruption, battery aur device behavior validate karo. Current service sirf explicit short self-test hai.
- **Phase 52 — Wake model:** Hey/Hye/Hi/Hai/Aye Firangi coverage wala suitable offline keyword model choose/train/integrate karo; library + model/data licensing, accuracy, false wakes aur resource use verify karo.
- **Phase 53 — Wake settings:** Sensitivity/variant/debounce/cooldown ko real detector se connect karo; secure preference migration, user controls aur device settings behavior test karo.
- **Phase 54 — Audio interruption:** Calls, other recordings, mic mute, audio focus, background restrictions aur pause/resume policy implement aur OEM/devices par verify karo.
- **Phase 55 — VAD:** Current sound-energy heuristic ko speech detection na samjho; real VAD/endpointing choose, integrate, calibrate aur noisy/quiet real-audio tests karo.
- **Phase 56 — Recognition:** Supported Hindi/English/Hinglish models, on-device availability, provider data/network privacy, accuracy, timeout/cancellation aur transcript-to-command safety validate karo; optional backend fallback abhi nahi hai.
- **Phase 57 — TTS:** General response playback, Hindi/English voice selection, Indian number/₹/math formatting, provider privacy/offline behavior aur device tests complete karo.
- **Phase 58 — Barge-in:** Spoken Stop/Ruko/wake interruption, audio focus handoff, reliable stop aur safe microphone reopen implement/test karo; abhi manual cancellation hi hai.
- **Phase 59 — Wake bridge:** Real wake event ko avatar, optional chime, recognition aur task lifecycle se connect karo; false triggers, consent, screen state aur emergency stop test karo.
- **Phase 60 — Offline commands:** Voice-driven safe commands, supported flashlight/app/timer/settings actions, explicit confirmation, permission fallback, localization aur actual OS behavior complete/test karo. Explicit confirmation aur stop-epoch ke saath 1–60 minute timer intents aur rear flashlight requests implemented hain; fake/host aur emulator UI checks pass hain, lekin physical torch, OS/clock app/device behavior unverified hai.

### 61–70: Gemini, context, vision efficiency aur usage

- **Phase 61 — Gemini gateway:** Current model availability/API behavior, server credentials, provider privacy, live staging calls, timeouts/errors aur budget verify karo; gateway abhi production routes se disconnected hai.
- **Phase 62 — API key pool:** Cross-worker/distributed coordination, durable cooldown, provider-project quotas, rotation/recovery aur concurrency/failover controls design/test karo; process-local prototype par production quota depend na karo.
- **Phase 63 — Prompts:** Language/identity, untrusted input separation, task context, prompt-injection and sensitive-data controls evaluate karo; prompts ko authorization ya safety guarantee na maano.
- **Phase 64 — Action schema:** Proposals ke liye server/client validation, allowlists, grounding, authorization, freshness aur explicit confirmations integrate karo; schema alone action permission nahi hai.
- **Phase 65 — Agent endpoints:** Current `/agent/chat` aur `/agent/step` guarded 503 hain. Trusted session/consent, independent security policy, atomic quota/cost reservation, input validation aur safe execution ready/test hone ke baad hi enable karo.
- **Phase 66 — Context:** Disconnected process-local prototype ke tasks original token/session expiry ya 15-minute TTL par expire hote hain, cleanup lazy hai; mocked clock/expiry tests add hain. Real consent/session lifecycle, logout/revocation/stop cleanup, worker boundaries, retention/privacy aur prompt integration implement/test karo; process-local lazy-expiry prototype ko durable history na samjho.
- **Phase 67 — Images:** Actual consented capture/upload, server-enforced plan limits, secure crop/redaction, Android bitmap/JPEG codec, native memory aur device behavior test karo. No real screenshot pipeline abhi connected hai.
- **Phase 68 — Math/study:** Experimental authenticated calculator endpoint aur manual Android screen source add hain; signed/zero-coefficient linear cases, rounding indication aur exact-rational EMI half-paise fix + reference tests add hue. Android form financial/percentage bounds aur strict bounded response presentation source + Kotlin host checks add hain (Android build/device tests nahi). Android build/device/session/privacy verify karo, agent/TTS integration safely complete karo, supported operations, Hindi/English explanations, unsupported/general questions aur GST/EMI accuracy/disclaimers independently validate karo.
- **Phase 69 — Recovery:** Fresh screen observation, safe user handoff, bounded retries, task state aur stop integration implement/test karo; advice-only prototype UI actions nahi karta.
- **Phase 70 — Usage/cost:** Actual provider usage capture, unknown-usage handling, pricing/version/currency, MongoDB live write/TTL/failover, idempotency aur cost reconciliation test karo. Existing usage events quota/billing enforcement nahi hain.

### 71–80: Grounding, actions, verification aur privacy

- **Phase 71 — UI tree:** Real accessibility traversal ke liye bounded collection, sensitive-label suppression, app/window scope, privacy/consent, stale-node handling aur Android device tests implement karo; existing JSON synthetic hai.
- **Phase 72 — Grounding:** Real accessibility + vision coordinates ko window/inset/rotation/occlusion/ambiguity ke saath reconcile karo; user intent aur target authorization independently verify karo.
- **Phase 73 — Action execution:** Gestures/scroll/navigation/settle delays aur post-action verification implement karo; action-time freshness, allowed packages, race handling aur stop/cancel safety bina prove kiye executor enable na karo.
- **Phase 74 — Text/apps:** Unicode input, policy-safe fallback, explicit user-selected app matching, PackageManager visibility, package verification aur no-secret logging implement/test karo; preview suggestions launch nahi karti.
- **Phase 75 — Human verification:** User ko CAPTCHA original app/site par khud complete karne ya accessible alternative use karne do; current state sirf manual handoff hai. Future behavior mein explicit consent aur service rules follow karo; automatic processing abhi nahi hai.
- **Phase 76 — OTP task:** One-time listener ka package/sender identity limitation, notification permission scope, code retention, lifecycle/expiry/revocation aur user verification real device par validate karo; screen-active timer se approximately 60-second clearing aur stale-timer guard source/host checks mein add hain, device par unverified; agent auto-fill abhi absent hai.
- **Phase 77 — Recovery/sharing:** User-controlled DownloadManager flow aur one-file share handoff add hue. Real fixed public HTTPS download aur synthetic URI-scope tests API 35 emulator par pass hain; redirect/integrity, actual share chooser/provider, recipient verification, privacy aur physical-device behavior pending hain. Browser/form error handling aur broader no-blind-retry integration abhi pending hain.
- **Phase 78 — Task state:** Observe → Think → Act → Verify ko real task/session, step caps, general loop detection, status, error/abort, lifecycle aur emergency stop se securely integrate karo.
- **Phase 79 — Risk guard:** Payment, call, delete, ID aur ambiguous recipient ke liye exact action/recipient-bound user confirmation enforce karo; expiry/replay/race, masked/full ID choice aur PDF password reminder UX test karo.
- **Phase 80 — Documents/privacy:** Camera math, PDF reader/translator, user-controlled history, retention/deletion, actual sensitive-data redaction aur privacy controls implement/test karo; current screen reminders only hain.

### 81–90: Quotas, UPI billing aur owner dashboard

- **Phase 81 — Quotas:** Server-side monthly task/model-token/step caps, trusted owner policy, atomic reservations, concurrency, unknown provider usage, overrun/reconciliation aur exhausted-plan response implement/test karo.
- **Phase 82 — Activation codes:** Secure high-entropy code issuance, verified-email/order binding, expiry, hashed storage, key rotation, rate limits aur atomic single-use consume implement karo; current token comparison stateless hai.
- **Phase 83 — UPI orders:** Authenticated server-backed plan listing, price snapshot, QR/UTR submission, duplicate/fraud controls, independent payment reconciliation aur owner alert implement/test karo; UTR alone payment proof nahi.
- **Phase 84 — Approval:** Fresh owner authentication/authorization, idempotent transactional approve/reject, code generation, durable outbox, invoice/code delivery aur failure/recovery test karo.
- **Phase 85 — Redemption:** Verified eligible buyer, exact approved order/unused unexpired code, atomic one-time consume, account activation/extension, order update, concurrency/failover aur confirmation implement/test karo.
- **Phase 86 — Plans UI:** Real server catalog, account quota/expiry, UPI/UTR, redemption, purchase history, loading/errors aur accessibility implement karo. ₹20/₹40/₹60 current cards **not-for-sale examples** hain.
- **Phase 87 — Expiry:** Synchronous entitlement enforcement, renewal/rollover policy, scheduler, deduplicated reminders, durable email, concurrency aur expiry-boundary tests implement karo.
- **Phase 88 — Owner UI:** Existing Settings → owner sign-in ko real Android/backend/Brevo par validate karo; secure owner session/logout, recovery aur admin navigation complete karo.
- **Phase 89 — Purchase ledger:** Authorized paginated/filterable buyer/order/UTR/status/date/code ledger, approval queue, reconciled revenue/refund/tax/fees, actual AI cost aur clearly defined net metrics implement/test karo. Current numbers synthetic hain.
- **Phase 90 — Owner controls:** Authorized session management/bans, plan gifts/extensions, pricing/quotas, model/key management, tamper logs, announcements, maintenance, CSV aur optional web panel implement karo; step-up review, audit logs, secret custody aur race-safe mutations add karo.

### 91–100: Update, testing, legal, CI aur launch

- **Phase 91 — OTA:** Trusted release metadata/repository, bounded secure download, final APK signer/package/version/hash verification, file-replacement protection, anti-rollback aur explicit installation consent implement/test karo; current local digest comparison installer nahi hai.
- **Phase 92 — Performance:** Actual devices par idle/foreground memory, CPU, battery, thermal, bitmap/codec aur projection lifecycle profile karo; future wake/ImageReader implementation ka cleanup aur resource budgets separately test karo.
- **Phase 93 — OEM:** Samsung, Xiaomi/Redmi/POCO/HyperOS, Oppo/Realme aur Vivo ke representative OS builds par permissions, listener, overlay, projection, screen-off, process death, stop aur battery restrictions test karo; matrix abhi unexecuted hai.
- **Phase 94 — Security audit:** Full content/history/artifact secret scan, dependency review, release signing, pin rotation, official URL, session races, privacy, abuse/fraud aur independent security review complete karo. Client checks ko attestation na samjho.
- **Phase 95 — Backend tests:** Disposable single-node replica CI job configured but unexecuted; hosted result verify karo. Real replica-set/Brevo/provider integration, auth/transfer/integrity races, approval/redemption, quotas, owner bypass, billing failover aur Gemini failures ka coverage implement/run karo; unimplemented workflows ko passed mark na karo.
- **Phase 96 — Android tests:** Official Gradle/JUnit/instrumentation + real-device tests for wake variants/debounce, signer/integrity, sessions/TLS, OTP, tree bounds, action confirmation, task loops, stop/privacy aur lifecycle complete karo; existing host/shim tests Android runtime nahi hain.
- **Phase 97 — Legal:** Operator/contact, jurisdictions/age rules, accessibility disclosure, privacy notice, terms, actual vendors/data flows, consent, rights, retention/deletion, support/refunds aur incident process counsel se review/approve karao; current legal text draft hai.
- **Phase 98 — CI/release:** Offline aur disposable single-node MongoDB integration CI jobs configured but not hosted-run; GitHub par run/inspect karo aur Mongo image digest verify/pin karo; Android test/build/sign/publish pipeline, restricted signing custody/approvals, pinned toolchain/dependencies, provenance, final APK/certificate/DEX hashes aur rollback establish karo. Signed-release workflow abhi scaffold hai.
- **Phase 99 — Deployment:** Hosting/MongoDB Atlas ya suitable equivalent, replica-set/network permissions, verified Brevo sender, provider terms/actual quotas/cost, monitoring/alerts, secure secrets, encrypted backups aur isolated restore/failover drills complete karo. Abhi kuch deploy ya live verify nahi hua.
- **Phase 100 — Launch rehearsal:** Sab prerequisites ke baad staging/synthetic accounts aur payment sandbox mein install → signup/OTP → session lock/transfer → wake/assistant → UPI order → owner approval → code delivery/redemption → ledger/support test karo; failures, evidence, retest aur legal/security/engineering sign-offs record karo. Rehearsal abhi blocked/not executed hai.

### Shared blockers aur operator decisions — bhi pending

- **Consent/privacy:** Har sensitive capability ke liye clear in-app disclosure, scoped opt-in, revoke/stop, minimal data collection, secure-window behavior, retention/deletion aur independent privacy/accessibility review complete karo.
- **Trust boundaries:** Account roles, user actions, payment verification aur quotas ka final decision trusted server par rakho; client flags, synthetic reviews, reported hashes aur example calculations ko proof na maano.
- **Operational setup:** Operator/support/legal contacts, supported countries/languages/devices, hosting and data regions, real AI budgets, email sender/domain, payment reconciliation, backups aur incident/restore owners choose karo; current provider limits aur costs independently verify karo.
- **Release/security:** Signing-key custody/rotation, official distribution URL, verified certificate/SPKI pins, artifact provenance, secret scanning, dependency/SBOM policy, monitoring, security incident/rollback aur abuse response establish karo. Credentials/private keys chat ya repository mein share na karo.
- **Acceptance:** Har implementation ke liye real tests/evidence aur responsible reviewer record karo; pending/live-skipped ko complete mark na karo. No full Android build, live DB/provider, paid flow, signed release ya launch rehearsal abhi verified hai.

**Previous verification history:** 493 backend tests passed, 15 skipped; 26 source checks passed; selected Kotlin host/fake checks passed. Latest results upar diye gaye hain; ye live integration, Android-device test ya launch approval nahi.

</details>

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
| Phase 42: floating avatar | ⏳ New source unverified; real wake/device pending | Free drag and tap-to-preview; no audio activation. |
| Phase 43: edge tuck | ⏳ Changed; device/gesture tests pending | Tuck removed; new free-position placement is unverified. |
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
| Phase 77: recovery/sharing | ⏳ Partial | User-controlled download and single-file share handoff; one live HTTPS emulator download and synthetic share checks passed. Redirects, actual share chooser/provider, recipient confirmation, physical devices and recovery pending. |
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
- ⏳ Docker available environment mein `docker compose config` aur `docker compose up -d` ke baad MongoDB startup verify karna. Docker is environment mein installed nahi hai.
- ⏳ Docker verification pass hone ke baad Phase 01 ka final acceptance mark karna. User ke request par Phase 02 ka local implementation shuru kiya gaya; Phase 01 ka blocker abhi bhi open hai.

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
- ⏳ Docker image build aur container startup test — Docker is environment mein installed nahi hai.
- ⏳ Docker verification ke baad Phase 02 ka final acceptance mark karna. MongoDB aur Brevo code add hua hai, lekin live service verification pending hai.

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
- ⏳ Live MongoDB par actual startup, indexes, unique constraint aur integration test verify karna. `MONGO_TEST_URI` aur MongoDB server yahan available nahi hain.
- ⏳ Docker environment mein Phase 01/02 checks ke saath MongoDB integration verify karne ke baad Phase 03 ka final acceptance mark karna.
- ⏳ Motor ke upstream deprecation ke kaaran production se pehle PyMongo async driver migration evaluate karna.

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
- ⏳ Isolated live MongoDB par nonce TTL index aur concurrent single-use integration test verify karna; server yahan available nahi hai.
- ⏳ Phase 04 ka final acceptance live nonce/security tests ke baad mark karna; auth routes, active-session guard aur rate limits ka mocked integration add hua hai.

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
- ⏳ Verified Brevo sender ke saath real SMTP connection aur controlled inbox delivery test. Credentials, sender/domain aur suitable outbound network yahan available nahi hain.
- ⏳ Real delivery test aur failure handling review ke baad Phase 05 ka final acceptance mark karna. OTP/billing integration future phases mein hai.
- ⏳ Production ke liye durable/secure delivery strategy, rate limits, monitoring aur bounce tracking evaluate karna: current queue process restart par lost hoti hai.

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
- ⏳ Isolated live MongoDB par owner/settings/release seed aur idempotency test run karna; server yahan available nahi hai.
- ⏳ Real database verification ke baad Phase 06 final acceptance mark karna. Owner authorization, quota enforcement aur actual APK release pending hain; inactive commercial plan defaults Phase 07 mein add hue.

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
- ⏳ Isolated live MongoDB par plan seed, price preservation aur idempotency test run karna; server yahan available nahi hai.
- ⏳ Billing, quota enforcement aur owner authorization implement/test karke hi plans activate karna. Current records inactive hain; koi zero-loss guarantee nahi hai.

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
- ⏳ Isolated live MongoDB par seeded-record/model roundtrip test run karna; server yahan available nahi hai.
- ⏳ Future routes/repositories mein request DTOs, authorization aur model validation enforce karna; direct MongoDB writes Pydantic checks bypass kar sakte hain.
- ⏳ Database schema/migration review aur live verification ke baad Phase 08 final acceptance mark karna.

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
- ⏳ Isolated live MongoDB par aggregation pipeline, TTL index aur concurrent rate limiting verify karna.
- [x] ✅ Signup initiation par OTP-send guard integrate kiya; valid request par hashing/writes se pehle check hota hai.
- [x] ✅ Password login par rate guard integrate hua; credential verification se pehle check hota hai.
- [x] ✅ Transfer request/confirmation par login aur OTP guards integrate hue.
- ⏳ Code redemption aur agent routes banne par guard integrate karna; invalid-body aur edge IP protection bhi pending.
- [x] ✅ Signup resend ke liye 60-second cooldown add hua; signup aur resend hourly `otp_send` bucket share karte hain.
- ⏳ Provider-wide SMTP/API budgets aur deployment-specific trusted-proxy handling implement/test karna; per-IP/email caps akela provider quota guarantee nahi karte.
- ⏳ Live verification aur route integration ke baad Phase 09 final acceptance mark karna.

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
- ⏳ Isolated live MongoDB par health read test run karna aur Docker image/startup verify karna; yahan server/Docker available nahi hain.
- ⏳ Reverse proxy, cloud aur third-party logs ka privacy audit karna; safe application logger unhe control nahi karta.
- ⏳ Production maintenance middleware tested on synthetic/disposable replica; actual deployment and future auth/billing-specific error codes pending. Health endpoint khud sirf status report karta hai.
- ⏳ Live verification aur deployment log audit ke baad Phase 10 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **128 passed, 4 skipped**; live MongoDB tests skip hue. Ek dependency deprecation warning hai.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**.
- ✅ `.venv/bin/python -m pip check` — no broken requirements.
- ⏳ Live MongoDB health integration aur Docker verification — **not run**; isolated MongoDB server aur Docker required.

## Phase 11 — Task checklist

- [x] ✅ Name, age, mobile, email, password aur language preference validate karke unverified account aur Argon2id hash create kiya.
- [x] ✅ Six-digit OTP ka purpose/email-bound keyed digest aur ten-minute expiry store; user id binding aur Brevo volatile queue integration.
- [x] ✅ Signup par rate limiting, bounded hashing, unique-email duplicate handling, partial TTL aur best-effort compensation; mocked failure/concurrency tests pass.
- ⏳ Isolated live MongoDB par unique/index/TTL behavior aur concurrent signup verify karna; real Brevo SMTP/inbox delivery test karna.
- ⏳ Mail loss, process crash aur partial/uncertain writes ki durable recovery aur operational monitoring design karna; 202 delivery guarantee nahi hai.
- ⏳ Unverified accounts ki broader recovery, enumeration/timing aur distributed abuse hardening, provider-wide budget aur edge request controls implement/test karna.
- [x] ✅ Phase 12 mein OTP expiry, attempt limit, single use aur transactional verification/session creation code add hua; live validation pending.
- [x] ✅ Phase 13 mein signup-only resend aur generation handling add hui; live validation pending.
- ⏳ Session enforcement aur broader recovery ke bina auth usable nahi hai.
- ⏳ Live verification aur outstanding reliability/security work ke baad Phase 11 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **144 passed, 5 skipped**; live MongoDB tests skipped. Starlette deprecation aur Pydantic field metadata warnings hain.
- ✅ `python3 -m unittest discover -s tests -v` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live MongoDB, real Brevo delivery aur Docker — **not run**; isolated deployment, configured account aur Docker required.

## Phase 12 — Task checklist

- [x] ✅ Signup verification request, six-digit code validation, per-IP/email guard aur generic invalid-code response.
- [x] ✅ OTP expiry, user/purpose binding, single use aur per-code five-attempt limit; latest-code selection.
- [x] ✅ Snapshot/majority MongoDB transaction mein code consume, verified status, unverified TTL field unset aur one-hour initial session/token.
- [x] ✅ Best-effort Brevo welcome template/queue aur mocked concurrent attempts, rollback, locked/expired OTP, fail-closed aur HTTP tests.
- ⏳ Isolated MongoDB replica set par transaction concurrency, TTL races, rollback, unknown commit/failover aur uniqueness tests run karna; current standalone Compose supports nahi karta.
- ⏳ Real Brevo controlled inbox par signup/welcome delivery verify karna; queue volatile aur best effort hai.
- ⏳ Lost response/unknown commit ke liye safe session recovery, anti-abuse/provider-wide budget aur durable mail design karna.
- [x] ✅ Phase 14 mein password login aur issuance lock add hue; live verification pending.
- [x] ✅ Phase 15 mein OTP session transfer ka database transition add hua; live verification pending.
- [x] ✅ Phase 16 mein `/auth/session` par active-session/ban guard add hua; live verification pending.
- [x] ✅ Phase 17 mein guarded current-session logout add hua; live verification pending.
- ⏳ Future protected routes par guard aur live security tests pending; real users ke liye use na karein.
- ⏳ Live verification aur outstanding security/recovery review ke baad Phase 12 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **168 passed, 6 skipped**; live MongoDB tests skip hue; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur real Brevo inbox tests — **not run**; `MONGO_REPLICA_TEST_URI` isolated replica set aur configured Brevo required.

## Phase 13 — Task checklist

- [x] ✅ Signup OTP resend endpoint, shared 3/hour per-email and 20/hour per-IP `otp_send` request cap aur 60-second server-time cooldown.
- [x] ✅ MongoDB transaction mein user OTP generation increment aur naya 10-minute digest; verification current generation hi accept karta hai, including legacy generation-zero records.
- [x] ✅ Still-unexpired OTP values ka collision check, generic eligibility response aur best-effort volatile Brevo queue.
- [x] ✅ Mocked cooldown, concurrent resend/verify, rollback, TTL deletion, collision, unknown commit, queue failure aur HTTP guard tests.
- ⏳ Isolated live MongoDB replica-set par transaction/write-conflict/TTL/failover tests aur real Brevo controlled-inbox delivery test; standalone Compose supported nahi.
- ⏳ Durable delivery aur unknown-commit recovery, coordinated generation-aware deployment, provider-wide budgets aur quota-exhaustion/abuse protection.
- ⏳ Expired-account/session recovery, durable reset delivery aur future protected routes par active-session integration pending hain.
- ⏳ Live verification aur outstanding reliability/security review ke baad Phase 13 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **188 passed, 7 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur real Brevo inbox tests — **not run**; `MONGO_REPLICA_TEST_URI` isolated replica set aur configured Brevo required.

## Phase 14 — Task checklist

- [x] ✅ Email/password login, generic 401 responses, fail-closed rate limiter aur bounded Argon2 verification; missing accounts par dummy verification.
- [x] ✅ MongoDB atomic conditional session acquisition; valid active session par 409 `SESSION_ALREADY_ACTIVE`, UTC-hour-masked start time aur fixed-choice friendly phone label.
- [x] ✅ Signup verification ke initial session mein optional friendly label aur server-side start time; no hardware identifiers.
- [x] ✅ Mocked concurrent login, password-change race, expiration, invalid session state, error redaction, lost-write uncertainty aur HTTP guard tests.
- ⏳ Isolated live MongoDB par concurrent login, server-time predicates aur failover test; real signup-to-login/Brevo aur deployment proxy verification bhi pending.
- [x] ✅ Phase 15 mein OTP session transfer ka database transition add hua; live verification pending.
- [x] ✅ Phase 16 mein `/auth/session` par active-session/ban/version guard add hua; live verification pending.
- [x] ✅ Phase 17 mein guarded current-session logout add hua; live verification pending.
- ⏳ Future protected routes, lost-response recovery aur expiry cleanup implement/test karna. Real accounts ke liye tokens use na karein.
- ⏳ Login abuse controls, password rehash-on-login, operational recovery aur real deployment security review pending.
- ⏳ Live verification aur outstanding security/recovery review ke baad Phase 14 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **215 passed, 8 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live MongoDB/failover, replica-set signup aur real Brevo inbox tests — **not run**; isolated MongoDB aur configured Brevo required.

## Phase 15 — Task checklist

- [x] ✅ Password-authenticated transfer request aur confirmation, shared login/OTP guards, 60-second cooldown aur generic errors.
- [x] ✅ User/current session/version/generation-bound hashed OTP; expiry, single-use aur five-attempt checks; transaction mein database session replacement/version increment.
- [x] ✅ Brevo OTP queue aur successful transfer ke baad best-effort security alert; mocked concurrency, stale code, rollback, cancellation, password aur delivery failure tests.
- ⏳ Isolated live MongoDB replica-set concurrency/failover/TTL tests aur real Brevo OTP/alert inbox delivery verify karna; standalone Compose supported nahi.
- [x] ✅ Phase 16 ka dependency `/auth/session` par current session ID/version, expiry aur ban checks karta hai; mocked transfer mein old token reject hua. Signature-only validation ab bhi purane token ko accept kar sakti hai.
- ⏳ Har future protected route par dependency integrate karna aur live replica-set par old-token rejection verify karna.
- ⏳ Durable mail, idempotent unknown-commit recovery, provider-wide abuse controls aur session transfer deployment review pending.
- ⏳ Live verification aur old-token rejection enforcement ke baad Phase 15 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **242 passed, 9 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur real Brevo OTP/alert delivery — **not run**; Phase 16 old-token rejection mocked tests mein pass, live test pending.

## Phase 16 — Task checklist

- [x] ✅ User bearer-token dependency, JWT validation aur current MongoDB user/session, version, expiry aur ban checks; mismatch par 401 `SESSION_REVOKED`.
- [x] ✅ `/auth/session` aur `/auth/logout` par guard integrated; mocked transfer/logout ke baad old token reject hota hai; signature-only validation ka limitation documented.
- [x] ✅ Primary linearizable read, unique-email index hint, bounded timeout aur 503 fail-closed behavior; sensitive fields response/logs se excluded.
- [x] ✅ Mocked invalid/duplicate headers, invalid/expired tokens, bans, state mismatch, malformed documents, timeout, lifecycle aur transfer tests.
- ⏳ Isolated live MongoDB replica set par linearizable index/query, transfer/old-token rejection, concurrent updates aur failover verify karna; yahan server available nahi hai.
- ⏳ Har future user-protected route par dependency explicitly integrate karna; sensitive writes mein session/version/state atomic predicates aur long-lived stream rechecks design karna.
- ⏳ Pre-auth IP/edge limits, trusted proxy, operational capacity aur owner-specific authorization implement/test karna; guard global middleware nahi hai.
- ⏳ Live verification aur future route integration ke baad Phase 16 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **265 passed, 10 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/linearizable/failover test — **not run**; `MONGO_REPLICA_TEST_URI` isolated transaction-capable replica set required.

## Phase 17 — Task checklist

- [x] ✅ Guarded `POST /auth/logout` current user session ID, expiry aur metadata clear karke version atomically increment karta hai; acknowledged success par 204.
- [x] ✅ Session ID/version, verified/ban flags, scalar types aur token/session expiry ke conditional predicates stale logout ko naya session clear karne se rokte hain.
- [x] ✅ Mocked logout/transfer races, pending transfer OTP invalidation, old-token rejection aur naya login/version tests.
- [x] ✅ Majority-write requirement, failure/timeout/cancellation/unknown-outcome, replay aur sanitized HTTP error tests.
- ⏳ Isolated live MongoDB replica-set par real compare-and-set, linearizable old-token rejection, transfer/logout race aur failover verify karna; yahan server available nahi hai.
- ⏳ Har future protected route par guard aur sensitive writes par atomic state predicates integrate karna; in-flight requests ko automatic cancellation nahi milti.
- ⏳ Pre-auth edge limits, session recovery, live owner logout verification aur deployment privacy/security audit pending.
- ⏳ Live verification aur security/recovery review ke baad Phase 17 final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **293 passed, 11 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/logout-transfer race aur failover test — **not run**; `MONGO_REPLICA_TEST_URI` isolated transaction-capable replica set required.

## Phase 18 — Task checklist

- [x] ✅ Password reset request/confirm routes, generic request response, shared rate limits aur Brevo OTP template integrated.
- [x] ✅ Generation/cooldown, keyed OTP digest, expiry, attempt limit aur transactional single-use confirmation.
- [x] ✅ Password hash update, active session clear aur version increment transaction mein; old guard token, stale transfer aur login snapshot mocked tests.
- [x] ✅ Queue failure, unknown outcome, rollback, replay aur validation tests; bounded password hashing.
- ⏳ Isolated live replica-set, concurrent reset/login/transfer, failover aur actual Brevo delivery verify karna.
- ⏳ Enumeration/timing, provider abuse, shared limiter, durable delivery/recovery aur production security review pending.
- ⏳ Live verification aur review ke baad final acceptance mark karna.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **300 passed, 12 skipped**; live MongoDB tests skipped; dependency warnings hain.
- ✅ `python3 -m unittest discover -s tests -q` — **7 scaffold checks passed**; `pip check`, `git diff --check` aur roadmap ordering pass.
- ⏳ Live replica-set/failover aur Brevo inbox delivery — **not run**; isolated services required.

## Phase 19 — Task checklist

- [x] ✅ Seeded MongoDB owner credentials, bounded password verification aur owner-scoped 15-minute token.
- [x] ✅ Optional seeded email 2FA with generation, credential/session binding, expiry, attempt limit, transactional consume aur shared rate limits.
- [x] ✅ Mocked replay, race, rollback, queue failure, unknown commit, legacy password-only aur user-role separation tests.
- [x] ✅ Phase 20 owner authorization dependency aur session cleanup add karta hai; signed token alone authorization nahi hai.
- ⏳ Experimental owner logout source added; live authorization/revocation verification pending.
- ⏳ Isolated live MongoDB replica-set concurrency/failover, actual Brevo inbox delivery aur security/recovery review pending.
- ⏳ Existing owner ke 2FA/credential changes ka reviewed procedure aur durable mail/recovery implement karna.
- ⏳ Live verification aur review ke baad final acceptance mark karna.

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
- ⏳ Live replica-set, failover, simultaneous cleanup/touch/login, sharding/index aur load verification pending.
- ⏳ Future owner/business routes ko guarded router, route-specific authorization aur atomic write checks dena; owner logout live verification pending.
- ⏳ Production monitoring, edge throttling, secure recovery aur final security review ke baad acceptance mark karna.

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
- ⏳ JDK 17, Android SDK/NDK/CMake, Google Maven aur emulator/device available karke actual Gradle debug/release build, Kotlin unit aur instrumented tests chalana.
- ⏳ Real backend HTTPS origin aur verified independent primary/backup SPKI pins configure karke live TLS negative/backup/rotation tests chalana.
- ⏳ Keystore invalidation, backup/restore/OEM, R8/JNI/ABI packaging, signing, security review aur final acceptance pending.
- ⏳ Android auth/session integration, wake model, native integrity/attestation, owner UI aur release pipeline later phases mein pending.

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
- ⏳ Android Kotlin/NDK/ABI/R8 build, real release signer/DEX/URL, screen/accessibility/OEM aur emulator/device tests pending.
- ⏳ Client-to-backend integrity reporting/session interception, independent attestation aur safe release publishing pipeline pending.
- ⏳ Live MongoDB indexes/TTL/nonce races/failover, real Brevo alert delivery, abuse/privacy review aur final acceptance pending.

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
- ⏳ Android Gradle compilation, JVM/instrumentation tests, device/OEM permission flows, Compose accessibility/lifecycle aur release verification pending.
- ⏳ Real HTTPS/pin/backend integration, OTP/Brevo delivery, replica-set behavior, security review aur invalid-app reporting integration pending.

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
- ⏳ Actual screenshot/frame capture, assistant task integration, robust app identity verification aur comprehensive privacy/security review pending.
- ⏳ Contacts/calls/camera/media/calendar/SMS fallback features and their contextual permissions not implemented; revocation warning is dashboard-local only.
- ⏳ Android Gradle build, emulator/device/OEM, Android 14/15 projection, FGS/channel/rotation, permission denial/revocation aur accessibility testing pending.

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
- ⏳ Real microphone/wake/voice/task state integration, secure capture/action auto-hide, localization aur persistent service design pending.
- ⏳ Android Gradle build, instrumentation, TalkBack, gestures, rotation/insets, touch-through, permission revocation aur OEM/device tests pending.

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
- ⏳ Real recognized text/replies, real voice/task event feeds, speech/automation job cancellation and shake shortcut not implemented.
- ⏳ Actual screenshot/action integration, compositor/touch-through guarantees, Android Gradle build, real DND/volume/OEM/accessibility tests and independent safety review pending.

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
- ⏳ No continuous wake listener, Hey Firangi model, recognition, trained VAD, real command endpointing or reliable automatic interruption resume.
- ⏳ Official Android Gradle build, permission/lifecycle/race/recording behavior on devices, real audio accuracy, OEM/battery and privacy review pending.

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
- ⏳ Full ASR/Hinglish accuracy, provider offline/privacy, TTS number/math formatter, spoken barge-in, wake bridge and complete offline actions remain missing or unverified.
- ⏳ Official Android build, actual speech/microphone/timer provider behavior, permission/lifecycle/race/stop/locale/OEM tests and independent privacy review pending. See `docs/VOICE_AND_LOCAL_TOOLS.md`.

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
- ⏳ Functional agent routes, independently trustworthy integrity policy, atomic quota/cost reservation, safe executor, privacy/consent and real provider integration pending. Self-reported hashes are not attestation.
- ⏳ Cross-worker key management, live MongoDB replica-set/failover, model availability/cost/privacy and security review pending. See `docs/GEMINI_AGENT_EXPERIMENT.md`.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **413 passed, 15 skipped, 9 warnings**; no live DB or provider.
- ✅ `python3 -m unittest discover -s tests -q` — **19 passed**, source/XML/host checks only.
- ✅ `pip check`, backend compileall and `git diff --check` passed; no production deployment, Android integration or live network verification.

## Phases 66–70 — Isolated resource primitives

- [x] ✅ Bounded session-scoped memory, conservative recovery advice and explicit wait/stop behavior; no agent/task integration.
- [x] ✅ Android bitmap crop/resize, capped JPEG output source and local presets; synthetic host/fake tests and compile-only check.
- [x] ✅ Bounded Decimal arithmetic, simple linear/percentage/GST/EMI helpers with limited steps and English/Hindi text.
- [x] ✅ Optional usage-event model/store, explicit price estimates, majority/idempotent-write checks and new Mongo TTL/user indexes; fake DB tests only.
- ⏳ No real screenshot frames, plan enforcement, app math/TTS, actual planner recovery, provider usage capture, quota reservation, reconciliation or billing.
- ⏳ Session revocation/consent lifecycle, live MongoDB/index/TTL/failover, provider/token/cost validation, Android build/device/codec testing and privacy review pending. See `docs/AGENT_RESOURCE_PRIMITIVES.md`.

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
- ⏳ Live tree collection/vision, consent/privacy/grounding, actual gestures/scrolling/navigation, keyboard fallback, app selection, CAPTCHA crop/vision and user-facing automation remain incomplete.
- ⏳ Official Android build, device/OEM testing, genuine secure-window/overlay and accessibility/privacy/security review pending. See `docs/AUTOMATION_PREVIEW.md`.

### Verification results

- ✅ `android-app/tools/run_automation_preview_host_checks.sh` — synthetic JSON/grounding/action/app-match/manual-handoff tests only.
- ✅ `python3 -m unittest discover -s tests -q` — **20 passed**; source/XML/host checks only.
- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **438 passed, 15 skipped, 9 warnings**; no live DB or provider.
- ⏳ No official Android Gradle build, instrumentation, real accessibility nodes, gestures, CAPTCHA processing or device execution.

## Phases 76–80 — Task safety previews

- [x] ✅ Existing explicit one-time OTP task: extracted local heuristic for synthetic host testing and redacted `Found.toString()`; no new notification capability.
- [x] ✅ Disconnected enum-only task simulation with bounded steps, consecutive unchanged stop, status, abort and concurrency tests; no real action or verification.
- [x] ✅ Static recovery and risk advice; informational document sharing/password reminders on tools screen.
- ⏳ Real file sharing, enforced risk confirmations, live task execution and verification, document workflows, task history and comprehensive redaction remain absent. No masking selector or PDF handling.
- ⏳ Actual notification listener, Compose UI, Android build and device lifecycle/security tests remain pending. See `docs/TASK_SAFETY_PREVIEWS.md`.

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
- ⏳ Live quota enforcement/owner bypass, UPI/UTR/QR and payment verification, authenticated approval, single-use email-locked issuance/redemption, entitlement updates and Brevo delivery remain unimplemented.
- ⏳ Live replica-set transactions/concurrency/failover, delivery reconciliation, security/fraud/privacy review, Android UI and legal/compliance decisions required before real payments.

### Verification results

- ✅ `PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests` — **462 passed, 15 skipped, 9 warnings**; isolated/fake tests, no live database, payment provider or mail.
- ✅ `python3 -m unittest discover -s tests -q` — **21 passed**; source/XML/host checks.
- ⏳ No real billing, UPI verification, plan activation, quota enforcement, official Android build or device test.

## Phases 86–90 — Plan and owner previews

- [x] ✅ Explicitly non-purchasable static plan examples and Settings entry to existing owner sign-in; controls marked unavailable.
- [x] ✅ Disconnected UTC expiry comparison; no database, scheduler, notification or entitlement update.
- [x] ✅ Synthetic-only status/amount filtering and arithmetic with unknown cost retained; no real ledger or financial claim.
- [x] ✅ Source/host and synthetic backend tests, including no additional owner routes. See `docs/PLANS_OWNER_PREVIEWS.md`.
- ⏳ Real server-backed plan UI, UPI/UTR, redemption, expiry enforcement/reminders, verified ledger and owner management remain unimplemented.
- ⏳ Official Android build, UI/device testing, MongoDB replica-set concurrency/failover, real mail/payment and security/privacy/compliance review remain pending.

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
- ⏳ Trusted OTA source/signing/rollback, real performance/OEM/device tests, independent security review, transactional billing/quota and live DB/provider tests remain pending.
- ⏳ See `docs/RELEASE_READINESS_AUDIT.md` and `docs/PERFORMANCE_OEM_TEST_PLAN.md`; do not use for real accounts, payments or secrets.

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
- ⏳ Official Android build/device/instrumentation, legal review, GitHub CI run, signed release, real deployment/backup/mail/provider tests and full rehearsal remain pending.
- ⏳ See `docs/TEST_AND_RELEASE_STATUS.md`, `docs/LEGAL_DRAFT.md`, `docs/DEPLOYMENT_READINESS.md` and `docs/LAUNCH_CHECKLIST.md`. Not ready for real accounts or payments.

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

## Latest incremental verification — optional webhook watcher

- Added a standalone opt-in health watcher with consecutive-sample outage/recovery thresholds, a generic HTTPS webhook, fixed minimal event/status output, normal TLS verification, no redirects or implicit retries, and explicit failure exit. A 2xx is endpoint acceptance, not a delivered page; unknown outcomes may have been accepted. Process state is in-memory, so restarts/multiple instances can duplicate or miss alerts. It is not scheduled, deployed or connected to a real channel. See `docs/HEALTH_WATCH_REFERENCE.md`; tasks 62/63 remain open.
- Local backend **1033 passed / 105 skipped** and repository suite **53 passed**; pip check and diff check passed. Hosted manual [#53114157760](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53114157760), `9225638`, passed all jobs including synthetic webhook/TLS checks and **106 Android emulator cases, zero failures/skips**. Push [#53114211784](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53114211784), `5e060b9`, additionally passed backend/replica tests with multi-sample real-loopback outage/recovery. Neither tested a real webhook provider, on-call delivery, production scheduling or physical devices. No task checked in this increment.

## Latest incremental verification — health probe and secret-change rehearsal

- Added an opt-in one-shot health checker with fixed status/exit codes, bounded response, no redirects, normal HTTPS certificate/hostname verification and no URL/body/exception in its normal status output. Synthetic loopback HTTP/HTTPS tests include an untrusted certificate, trusted test certificate, mismatched hostname and malformed/oversized responses. It is not scheduled, deployed or connected to alert delivery; see `docs/HEALTH_PROBE_REFERENCE.md`. Tasks 62 and 63 remain open.
- Added signing-secret change behavior tests and `docs/SECRET_ROTATION_REVIEW.md`. Synthetic user/owner tokens, pending codes, fake rate windows and disposable Mongo session-lock/recovery behavior were checked; this is not a real rotation procedure, security approval, mail recovery, mixed-instance rollout or production rehearsal. Task 23 remains open.
- Local backend **1014 passed / 105 skipped**, repository suite **53 passed**, pip check and diff check passed. Push [#53109779119](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53109779119), `1842776`, passed backend and disposable Mongo replica tests with no replica skips; manual [#53109673875](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53109673875), `c971a3c`, passed all jobs including synthetic health probe and **106 Android emulator cases, zero failures/skips**. The manual run predates the rotation rehearsal; neither run is production/provider/physical-device proof. No task checked in this increment.

## Latest incremental verification — reference proxy and mail recovery design

- Reference NGINX strips cacheable upstream headers and provides no-store responses, peer limits, request bounds and selected forwarding-header replacement. It is **plaintext internal-only**, not an approved TLS ingress or deployed edge. Hosted manual [#53100374343](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53100374343), commit `8b9f52a`, passed synthetic proxy 200/404/413/429/502/outage checks and actual disposable API 200/503 through the proxy. Proxy privacy/peer-rate checks are limited to a synthetic marker and one source peer; actual CDN, logging, TLS, distributed load and deployment remain pending. See `docs/EDGE_PROXY_REFERENCE.md`.
- The same manual run passed all jobs, including backend, disposable Mongo and planned election, container, synthetic release and **106 Android emulator cases, zero failures/skips**. Local backend suite **985 passed / 104 skipped**, repository suite **53 passed**; pip check, compileall and diff check passed. Earlier manual proxy attempts #53099421629, #53099614908 and #53099986157 failed; the latter two showed respectively client deadline too short and an outage that could produce 504 rather than the assumed 502. Tests were corrected without treating those failures as passes.
- `docs/DURABLE_MAIL_OUTBOX_DESIGN.md` records crash, fencing, uncertain-SMTP, retention and security-review requirements only. No durable outbox, SMTP/provider reconciliation or operator recovery has been implemented; tasks 31 and 32 remain open.

## Latest incremental verification — production HTTP maintenance gate

- Production middleware reads a validated global flag from the Mongo primary using majority read concern before most HTTP requests. `true`, malformed/missing settings, errors or timeout fail closed with generic no-store 503; exact `GET /health` and authenticated user/owner `POST` logout are exempt. Development behavior remains unchanged. This introduces a database read per non-exempt production request and is not a barrier for in-flight work, WebSockets, background jobs, older processes or coordinated production cutovers. See `docs/HEALTH_AND_LOGGING.md`.
- Local backend suite on `74234dd`: **984 passed / 104 skipped**; repository suite **53 passed** and pip check passed. Additional no-body-consumption fake test passed locally on `2ca7e27`. Hosted manual [#53095820837](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53095820837), `74234dd`, passed backend, disposable replica (no skips), planned failover, container, synthetic release, prior-log inspection and 106 Android emulator cases without failures/skips. The maintenance replica test checks majority-written off/on/malformed/off transitions through ASGI, not production, proxy, load, partitions or maintenance during failover.

## Latest incremental verification — first 30 pending items, deployment preparation

- Reviewed the next 30 pending tasks and documented each boundary in `docs/NEXT_30_DEPLOYMENT_REVIEW.md`. No task was marked complete: real deployment/provider access, operating decisions, actual production evidence or independent review remain necessary for these items.
- Docker build context now limits top-level scope and filters selected sensitive filenames recursively. Actual Docker synthetic canary and disposable image/health smoke passed container job of manual run [#53092555233](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53092555233), commit `2733c61`. This is not a secret scanner: unknown files under app/ may enter the image. Earlier canary runs #53092333381 and #53092445039 failed and led to the fix; no real deployment was checked.
- Added current API route abuse inventory/change detection and synthetic Settings field tests. Local full backend suite **973 passed / 103 skipped**, repository suite **53 passed**, pip check and diff check passed. Skips include live integrations; production, provider credentials and live edge were not checked. Push [#53092750438](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53092750438), `b12f63d`, passed backend/source and disposable Mongo replica jobs; manual #53092555233, `2733c61`, passed all jobs with 106 Android emulator cases and no failures/skips. Neither run is production/provider/device evidence.

## Latest incremental verification — secure window and recognition boundaries

- Activity window requests `FLAG_SECURE` and shows a capture/casting notice. Internal review distinguishes secure display from overlay defenses and records scope limitations in `docs/OVERLAY_RISK_REVIEW.md`.
- Hosted manual run [#53079377067](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53079377067), commit `e2f9ad5`, passed all jobs: **106 Android emulator cases, zero failures/skips**, including synthetic screenshot positive control and real emulator microphone-permission denial preflight. Three isolated Kotlin voice checks also passed with fake Android APIs. Backend, disposable Mongo/replica election, container, synthetic release and bounded prior-log inspection passed. No real speech provider, actual audio, physical device or production release was tested.
- Earlier runs #53078260728 and #53078688165 failed the screenshot positive control before waiting for asynchronous frame updates; the corrected test passed in the run above. These runs did not establish a capture-protection failure or a pass. Other remaining recognition/provider and privacy work stays unchecked.

## Historical pending phase summary
- ⏳ **01–20:** Docker/live MongoDB replica-set, Brevo delivery, auth/session recovery and concurrency verification; owner logout live verification aur production operations pending.
- ⏳ **21–50:** Official Android build/device testing, real TLS/signing configuration, privacy/permission/overlay lifecycle aur production security validation pending.
- ⏳ **51–60:** Real offline wake-word engine/model and VAD, verified recognition and general speech output, barge-in, wake bridge aur complete offline commands (partial previews only).
- ⏳ **61–70:** Functional guarded Gemini agent and execution, integrated context/image/math/recovery, durable quota aur reconciled usage accounting (scaffolding only).
- ⏳ **71–80:** Real accessibility/vision automation, safe execution, task state machine, confirmation guards aur privacy (71–80 synthetic/manual/advice previews only; OTP task remains experimental source).
- ⏳ **81–90:** Real quota enforcement, UPI orders, Brevo activation, redemption, owner ledger aur admin tools (81–90 static/disconnected previews and experimental owner sign-in only).
- ⏳ **91–100:** Actual OTA, device profiling/OEM checks, independent security review, tests, legal, CI/release, deployment aur launch rehearsal (91–100 host/source previews, drafts and plans only; backend CI not yet run on GitHub).

## Historical external setup and decisions summary

- ⏳ MongoDB deployment, backup aur free-tier limits confirm karna.
- ⏳ Brevo transactional account, sender/domain verification, SMTP credentials aur delivery testing set up karna. Secrets repository ya chat mein share na karein.
- ⏳ Gemini model availability, current pricing, input/output quota caps, privacy terms aur budget controls verify karna.
- ⏳ Android release signing key, official download location aur certificate pin rotation plan establish karna.
- ⏳ Offline wake-word engine/model ki licensing, training, accuracy aur device performance validate karna.
- ⏳ Hosting, domain, mailbox aur provider quotas ke actual costs verify karna; ₹0 fixed hosting ek target hai, guarantee nahi.

## Progress update rule

Har phase ke baad is file mein completed work, test commands/results, skipped checks aur blockers update karo. Sirf placeholder ya unverified feature ko complete mark mat karo.
