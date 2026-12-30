#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" "$root/android-app/app/src/main/java/com/firangi/agent/ui/plans/PlanPreviewData.kt" \
  "$root/tests/host_kotlin/PlanPreviewHostCheck.kt" -include-runtime -d "$tmp/plan.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/plan.jar"
