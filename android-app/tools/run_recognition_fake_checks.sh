#!/usr/bin/env bash
# Fake Android APIs only: no OS, microphone, real provider, device or lifecycle execution.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root"/tests/host_kotlin/android_recognition_fakes/*.kt \
  "$root/tests/host_kotlin/MicServiceStub.kt" "$root/tests/host_kotlin/RecognitionHostCheck.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/ForegroundPresence.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/SpeechSamples.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/OnDeviceSpeechPreview.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/CooperativeStopRegistry.kt" \
  -nowarn -include-runtime -d "$tmp/recognition.jar"
"$java" -jar "$tmp/recognition.jar"
