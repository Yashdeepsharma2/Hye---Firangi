# Tests and release status (phases 96 and 98)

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
