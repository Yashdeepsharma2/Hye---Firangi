#!/usr/bin/env bash
# Runs selected pure Kotlin test methods with a tiny local JUnit shim; not an Android build.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" "$root/tests/host_kotlin/junit_fake/Test.kt" \
  "$root/tests/host_kotlin/PreviewUnitShimHostCheck.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/automation/"*.kt \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/WakeConfig.kt" \
  "$root/android-app/app/src/test/java/com/firangi/agent/automation/PreviewSafetyTest.kt" \
  "$root/android-app/app/src/test/java/com/firangi/agent/voice/WakeConfigTest.kt" \
  -include-runtime -d "$tmp/tests.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/tests.jar"
