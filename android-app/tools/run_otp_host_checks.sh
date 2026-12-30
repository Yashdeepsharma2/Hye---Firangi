#!/usr/bin/env bash
# Runs the real OTP gate/parser against minimal host-only clock/flow stubs.
# Requires a Kotlin/JVM compiler and JDK; does not exercise Android services.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/tests/host_kotlin/SystemClock.kt" "$root/tests/host_kotlin/Flow.kt" \
  "$root/tests/host_kotlin/OtpHostCheck.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/notifications/OtpWindow.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/notifications/OtpExtractor.kt" \
  -include-runtime -d "$tmp/otp-check.jar"
"$java" -jar "$tmp/otp-check.jar"
