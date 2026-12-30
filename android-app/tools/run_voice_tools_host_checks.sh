#!/usr/bin/env bash
# Pure Kotlin only; does not test Android services, recognition, TTS, UI or actions.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/android-app/app/src/main/java/com/firangi/agent/voice/LocalCommands.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/SpeechSamples.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/CooperativeStopRegistry.kt" \
  "$root/tests/host_kotlin/VoiceToolsHostCheck.kt" -include-runtime -d "$tmp/voice-tools.jar"
"$java" -jar "$tmp/voice-tools.jar"
