#!/usr/bin/env bash
# Fake APIs only; not an Android build, system TTS, device or privacy test.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/tests/host_kotlin/android_recognition_fakes/Content.kt" \
  "$root/tests/host_kotlin/android_recognition_fakes/Os.kt" \
  "$root/tests/host_kotlin/android_tts_fakes/TextToSpeech.kt" \
  "$root/tests/host_kotlin/MathSpeechFakeCheck.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/ui/math/MathSpeech.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/ui/math/MathSpeechText.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/ForegroundPresence.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/TalkingIndicator.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/CooperativeStopRegistry.kt" \
  -nowarn -include-runtime -d "$tmp/math-speech.jar"
"$java" -jar "$tmp/math-speech.jar"
