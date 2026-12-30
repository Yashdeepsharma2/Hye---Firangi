#!/usr/bin/env bash
# Pure Kotlin reminders only; no Android UI, files, encryption, recipient or share flow.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/android-app/app/src/main/java/com/firangi/agent/ui/privacy/DocumentChecklist.kt" \
  "$root/tests/host_kotlin/DocumentChecklistHostCheck.kt" -include-runtime -d "$tmp/document-checklist.jar"
"$java" -jar "$tmp/document-checklist.jar"
