#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" "$root/android-app/app/src/main/java/com/firangi/agent/core/notifications/OtpExtractor.kt" \
  "$root/tests/host_kotlin/OtpExtractionHostCheck.kt" -include-runtime -d "$tmp/otp.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/otp.jar"
