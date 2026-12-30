#!/usr/bin/env bash
# Pure cancellation registry logic only; no Android services or real automation.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/CooperativeStopRegistry.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/ForegroundVolumeShortcut.kt" \
  "$root/tests/host_kotlin/StopHostCheck.kt" -include-runtime -d "$tmp/stop-check.jar"
"$java" -jar "$tmp/stop-check.jar"
