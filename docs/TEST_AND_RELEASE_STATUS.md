# Tests and release status (phases 96 and 98)

## Current verified status

Hosted manual [run 52890380706](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52890380706) on `a3a9c53` passed offline backend/source, disposable single-node Mongo replica (no skips), container smoke, Android dev-debug/JVM and API 35 emulator instrumentation. New tests cover local synthetic CONNECT proxy, pin/hostname failure, owner sign-out, and no replay for selected uncertain POSTs. Local backend: 899 passed, 56 skipped; source: 38 passed. Prior manual runs 52889415261 and 52889670664 failed a CONNECT request-path assertion; corrected before the passing run. No real provider, production pin, physical-device, multi-node failover or release verification is implied.

Hosted [run 52886318915](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52886318915) on `77341b1` passed backend/source, disposable single-node MongoDB replica tests without skips, container smoke (including the running Uvicorn `--no-proxy-headers` flag), Android dev-debug assembly/JVM tests and API 35 emulator instrumentation. Local backend reported 875 passed, 54 skipped, 9 warnings; 38 source checks passed. This is not multi-node failover, live provider, production deployment, signed release or physical-device verification.

Hosted [run 52885376407](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52885376407) on `593dc66` passed offline backend/source, disposable single-node replica integration without skips, container smoke, Android dev-debug assembly/JVM and API 35 emulator instrumentation. The emulator tests include synthetic loopback TLS interceptor/session-client revocation, malformed responses, parallel calls, uncertain logout, and selected installed debug manifest boundaries. Gradle also ran synthetic release URL shape checks; no signed release was built. Earlier run 52884589124 failed on two Android test compilation errors, fixed before this passing run. The sandbox cannot inspect hosted full log archives; results come from job status and constrained annotations. These are not physical-device, live provider, multi-node failover or production security validation.

Hosted [run 52879872911](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52879872911) on `d07eeff` passed offline backend/source checks and all disposable single-node replica tests without skips, including multi-collection TTL behavior, signup OTP races, legacy signup BSON, shared reset/resend/transfer limits, transfer HTTP, and session cleanup/login/logout/reset races. This push did not run Android or container smoke. Local backend: 858 passed, 49 skipped, 9 warnings (skips require unavailable integrations); 37 source checks passed, pip check and compileall passed. The hosted replica job supplies the live coverage. These are not multi-node failover, production, real mail or physical-device tests.

GitHub Actions [run 52812995194](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52812995194) on `43ef4ff2d85ade9f3c3cbe8e1271ff1ad83028cf` passed the offline Python/source checks, disposable single-node MongoDB replica suite (no skips), disposable Docker Compose/backend image smoke (including non-root process and health failure on database outage), and Android debug app/test APK assembly, JVM tests and API 35 x86_64 emulator instrumentation. The emulator reporter rejects an empty or skipped test suite. These results do not cover physical devices/OEMs, release builds/signing, production deployment, multi-node failover, live email/providers or independent reviews. Debug APKs are not release artifacts. GitHub warned about Node 20 actions; logs are inaccessible from this sandbox aside from step statuses and annotations.

**Historical notes below describe the state at the time they were written, not the current run.** Earlier sections saying that no hosted build, live database, or instrumentation test ran are superseded by the result above.

## Android test coverage (96)

Selected JUnit source tests cover synthetic wake-configuration values/debounce and synthetic tree bounds, ambiguous grounding, label suppression and disabled execution. A lightweight host shim runs those test methods without Android or the real JUnit runner (`android-app/tools/run_preview_unit_shim_checks.sh`). Existing host scripts test other pure Kotlin components: `run_voice_host_checks.sh` uses numeric scores/audio samples (not speech or an actual wake model), `run_otp_host_checks.sh` uses a fake clock/flow (not a notification listener), `run_automation_preview_host_checks.sh` uses synthetic nodes/actions (not accessibility), and `run_update_digest_host_checks.sh` reads synthetic files (not signed APKs). The OTP gate script now includes the extracted parser source.

These are **not** an official Gradle build, actual JUnit/Android instrumentation run, device UI, hardware microphone, lifecycle, real notification, session network, certificate, accessibility or secure-window test. An Android risk-confirmation guard and real task state machine are not implemented and cannot be validated by tests. Existing source and JUnit files are not proof they compile with the official SDK until the Gradle build runs. Before release, add end-to-end permission denial/revocation, key/pin rotation, signed APK, session and data-loss, notification privacy, emergency stop, real OEM/device, screen-reader and adversarial lifecycle tests, in addition to independently reviewing and implementing missing features.

## Backend CI (98)

`.github/workflows/backend-ci.yml` runs on push, pull request and manual dispatch. The offline job installs direct dependencies for Python 3.11, runs `pip check`, backend pytest, source tests and `compileall`, with the live Mongo variables explicitly empty. A separate integration job is configured to start a **disposable unauthenticated** MongoDB 7.0.16 container on an isolated Linux runner, bind the published port to loopback, initialize a single-node replica set and run the backend suite with both live-test variables set. It fails if JUnit reports any skipped tests and removes the container even after failure. The container and database must never be used for real data; no credentials or secrets belong in the job. The MongoDB image version tag is mutable, not digest-pinned; independently verify and pin a trusted image digest before relying on it for supply-chain security.

Both jobs use read-only repository permissions, pinned checkout/setup-python action SHAs, checkout without stored credentials, no secrets or write permissions, and standard `pull_request`, not privileged `pull_request_target`. **No hosted run of the new integration job has been observed**; Docker is unavailable locally. The workflow YAML and offline bootstrap/skip-check tests were checked locally, not the container startup or live database tests. After a future push, inspect the actual run, troubleshoot failures and record evidence. Even a passing single-node replica test is not failover, multi-node durability, production security, load, Brevo, provider or device verification. Neither job runs Kotlin, Gradle, device tests or security scans. Direct requirements are pinned but transitive dependencies are not fully hash-locked; maintain a reviewed lock/SBOM and dependency scanning policy before release.

The Android signed-release workflow is still a manual scaffold: it does not build, sign, publish or access secrets. Do not place a signing key in Git, a pull-request job, public workflow logs or client code. Before enabling release automation, establish restricted environments and approvals, minimal scoped permissions, protected tags, controlled signing-key custody/rotation/recovery, trusted build provenance, exact verified dependency and toolchain versions, final APK package/certificate/DEX/digest verification, artifact access controls and safe release/rollback. Test a staging signer and inspect the final signed artifact independently. Publishing a public hash is useful evidence only when its distribution and signer are authenticated. No keys, official URL, real pins or release process were configured in this work.

## Local commands

```sh
PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests
python3 -m unittest discover -s tests -q
.venv/bin/pip check
# With a local JDK and Kotlin compiler configured:
android-app/tools/run_preview_unit_shim_checks.sh
android-app/tools/run_voice_host_checks.sh
android-app/tools/run_otp_host_checks.sh
android-app/tools/run_automation_preview_host_checks.sh
```

Tests needing `MONGO_TEST_URI` or `MONGO_REPLICA_TEST_URI` must use an isolated disposable database. The new integration job is configured to exercise them, but has not yet run here. Other operational and release blockers are recorded in `RELEASE_READINESS_AUDIT.md`, `PERFORMANCE_OEM_TEST_PLAN.md`, `DEPLOYMENT_READINESS.md` and `LAUNCH_CHECKLIST.md`.


## Unverified release and session changes

Release-record source validation now accepts only a constrained, unescaped ASCII `https://github.com/<owner>/<repo>/releases/download/<tag>/<asset>.apk` shape, without userinfo, query, fragment, non-default port, encoded paths or control characters. This only validates a URL's shape: it does not establish an approved owner/repository, authenticated release metadata, trusted APK signer, version, provenance, or protection from replacement. No downloader or installer has been enabled. Existing published metadata that used a formerly accepted but now unsupported URL will fail validation and can make `/health` unavailable; inspect and migrate such records before deploying this change. The allowed syntax deliberately excludes some valid GitHub URLs such as escaped tag/asset names; review the eventual official release policy separately.

Session cleanup source rejects boolean, non-finite, nonnumeric, nonpositive or over-one-day intervals and non-integer/out-of-range batch sizes. New opt-in replica test sources exercise user/owner state replacement, ban/role removal and idle transition between an initial guard read and the subsequent touch. The gate coordinates application-side ordering; these tests still need a disposable replica set and cannot establish multi-node failover, globally linearizable authorization, or cancellation of in-flight operations. **None of the new tests, Android checks, CI or builds were run in this batch.**


## Manual Android debug workflow — written, not run

`.github/workflows/android-manual-checks.yml` is a new **manual-dispatch-only** source workflow. It checks out without retaining credentials, requests runner JDK 17 and named Android 35/NDK/CMake packages, then intends to assemble the dev-debug app and instrumentation-test APK and run JVM unit tests. It does **not** boot an emulator, run instrumentation tests, configure release signing, upload artifacts or publish. The Android plugin normally signs debug APKs with a debug key; these are not release artifacts. No credentials or signing secrets are configured.

The workflow, SDK package setup, Gradle tasks, Compose instrumentation source and new dependencies have **not been run or validated**. SDK licensing, runner-provided tools and package availability could block it. The runner image and SDK tools are mutable, and dependency/plugin provenance and the wrapper JAR still need independent verification; the Gradle distribution has a configured checksum but this is not a complete supply-chain or signing review. Earlier GitHub billing/spending-limit issues prevented backend jobs from starting. A later manual backend run on the previous commit did start but failed its test steps; its logs could not be downloaded in this sandbox. The new Android workflow has not yet been dispatched. Obtain approval before manually dispatching; no test result or release readiness is implied.

The new `DocumentChecklistUiTest` instrumentation source uses synthetic choices and a synthetic lifecycle owner to exercise checklist pause/reset behavior and Hindi labels. It does not process a document, confirm real recipient identity, verify privacy, evaluate translation quality or replace real-device/screen-reader testing. A `PlanPreviewUiTest` source also checks static warning text, language switching and presence of a heading; it is not a real catalog or payment test. The manual workflow only assembles the test APK, not runs it.


## Verification resumed (2026-12-30)

On the current worktree, Python backend tests reported **854 passed, 23 skipped, 9 warnings**, and repository source tests **36 passed**. Nineteen Kotlin host/fake scripts passed using Kotlin 2.0.21 and a local JDK 17; these do not exercise a real Android runtime, microphone, system TTS, Compose, lifecycle or device. The image-buffer check needing an Android platform jar could not run locally. `pip check`, Python `compileall`, and `git diff --check` passed. The first backend collection exposed a Pydantic before-validator/discriminator conflict; after moving checks onto free-text aliases, 86 targeted tests and then the complete local backend suite passed. Skipped live database/provider scenarios and official Android builds remain pending.

GitHub workflow run #52797298481 was manually dispatched for the last pushed commit 1373176: its jobs started, and both failed in backend test steps with exit code 2. GitHub job logs could not be downloaded from this sandbox (EOF); the exact hosted failure cannot be confirmed from available annotations. This run predates the local fix and does not test the current worktree. The manual backend workflow now invokes the Android debug reusable workflow only on explicit `workflow_dispatch`; push/PR events do not invoke that Android job. The new hosted build has not yet run.


## Hosted debug verification (2026-12-30)

GitHub Actions [run 52800538755](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52800538755) on commit `e29974cd09481351bbeb267c19f95eb4778912c9` passed all three jobs: offline backend/source checks, live disposable single-node MongoDB replica integration, and Android `assembleDevDebug`, `assembleDevDebugAndroidTest`, `testDevDebugUnitTest`. This is not multi-node failover, Android instrumentation execution, release signing/publishing, or device/OEM validation. Full job log archives remain inaccessible from this sandbox (EOF); job step conclusions and annotations were available. GitHub warned that pinned checkout/setup-python actions target deprecated Node 20 and are forced to Node 24.

The failed previous Android attempts revealed a nonexistent settings constant and invalid Compose test imports; both were fixed before the passing run. The notification shortcut opens the app-specific notification settings, not general device notification settings.


## Additional single-node database verification

Hosted [run 52805785559](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52805785559) on `8e46383b55c6da4cdd1ae18ffa00b42d288e9eaa` passed the backend and source checks and disposable single-node replica integration job, including new real database tests for configured index keys/options, uniqueness, index conflict, nonce expiry and asynchronous TTL deletion, integrity challenge concurrency, simulated partial seed failure and conflict recovery. The replica job rejects skipped backend tests. This does not exercise live mail delivery, multi-node failover, production configuration or real user data. Android was intentionally skipped for that push; its last passing debug build was run 52800538755.

A cooldown fake test previously depended on a module-import timestamp and failed after the TTL wait; it now explicitly sets its creation time. Full hosted log archives were not accessible from the sandbox. Locally the backend suite reported 854 passed, 30 skipped, 9 warnings; repository source tests 36 passed. Two additional failure-reporter unit tests passed separately.

## Disposable MongoDB image references

The CI replica jobs and development Compose image are pinned to the registry digests observed by GitHub-hosted run 52905213009; manual run 52905602935 started the pinned images in single-node replica, three-node planned election and Compose/container smoke jobs. The CI image uses the 7.0.16 tag and Compose preserves the then-current `mongo:7` image via a separate digest. This makes those references reproducible; it is not verification of a publisher signature, vulnerability status, ongoing security updates, production suitability or support on every CPU architecture. Update deliberately with provenance/security review, compatibility testing and recorded new digests. Do not point disposable CI at existing data. Before changing an existing development MongoDB volume's image, check its version/feature compatibility and back it up; the pin is not a database migration or downgrade procedure.
