#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
KOTLINC="${KOTLINC:-kotlinc}"
JAVA_BIN="${JAVA_HOME:+$JAVA_HOME/bin/}java"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
"$KOTLINC" "$ROOT/android-app/app/src/main/java/com/firangi/agent/voice/WakeConfig.kt" \
  "$ROOT/android-app/app/src/main/java/com/firangi/agent/voice/PcmRingBuffer.kt" \
  "$ROOT/android-app/app/src/main/java/com/firangi/agent/voice/EnergyEndpoint.kt" \
  "$ROOT/tests/host_kotlin/VoiceHostCheck.kt" -include-runtime -d "$TMP/voice.jar"
"$JAVA_BIN" -jar "$TMP/voice.jar"
