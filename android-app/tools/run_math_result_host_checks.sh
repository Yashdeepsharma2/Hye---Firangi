#!/usr/bin/env bash
# Pure Kotlin response validation only; no Android UI, HTTP or calculation validation.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" "$root/android-app/app/src/main/java/com/firangi/agent/ui/math/MathResultPresentation.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/ui/math/MathSpeechText.kt" \
  "$root/tests/host_kotlin/MathResultHostCheck.kt" -include-runtime -d "$tmp/result.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/result.jar"
