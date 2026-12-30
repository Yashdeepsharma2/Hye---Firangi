#!/usr/bin/env bash
# Pure Kotlin validation only, not Android UI, lifecycle or network testing.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" "$root/android-app/app/src/main/java/com/firangi/agent/ui/profile/ProfilePresentation.kt" \
  "$root/tests/host_kotlin/ProfileHostCheck.kt" -include-runtime -d "$tmp/profile.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/profile.jar"
