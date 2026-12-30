#!/usr/bin/env bash
# Runs pure placement/state logic; does not simulate Android windows, animation or touch policy.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/android-app/app/src/main/java/com/firangi/agent/overlay/OverlayModel.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/overlay/OverlaySafetyGate.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/overlay/PreviewText.kt" \
  "$root/tests/host_kotlin/OverlayHostCheck.kt" -include-runtime -d "$tmp/overlay-check.jar"
"$java" -jar "$tmp/overlay-check.jar"
