#!/usr/bin/env bash
# Compile selected Android-facing code only; the service is stubbed, Compose excluded.
# Not an Android Gradle build, runtime/device test or privacy review.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
: "${ANDROID_JAR:?Set ANDROID_JAR to a trusted Android platform android.jar}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" -classpath "$ANDROID_JAR" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/LocalCommands.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/LocalCommandExecutor.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/AndroidFlashlight.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/FlashlightSession.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/SpeechSamples.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/SpeechPreview.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/OnDeviceSpeechPreview.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/ForegroundPresence.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/TalkingIndicator.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/CooperativeStopRegistry.kt" \
  "$root/tests/host_kotlin/MicServiceStub.kt" -d "$tmp/voice-tools.jar"
echo 'Selected Android-facing sources type-checked with a service stub (not an Android build or runtime test).'
