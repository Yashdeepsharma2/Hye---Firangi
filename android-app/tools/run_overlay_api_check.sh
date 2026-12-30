#!/usr/bin/env bash
# Type-check non-Compose overlay classes against a supplied Android API jar.
# This is not an Android Gradle build, UI test, emulator run, or security review.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
: "${ANDROID_JAR:?Set ANDROID_JAR to a trusted Android platform android.jar}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" -classpath "$ANDROID_JAR" \
  "$root/android-app/app/src/main/java/com/firangi/agent/overlay/OverlayModel.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/overlay/EdgeHandleView.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/overlay/GlowBorder.kt" \
  -d "$tmp/overlay.jar"
echo 'Non-Compose overlay source type-checked against supplied Android API jar (no Android runtime test).'
