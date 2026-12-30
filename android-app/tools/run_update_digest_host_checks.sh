#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/security/DexDigests.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/security/UpdateDigestPreview.kt" \
  "$root/tests/host_kotlin/UpdateDigestHostCheck.kt" -include-runtime -d "$tmp/test.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/test.jar" "$tmp"
