#!/usr/bin/env bash
# Pure geometry only; no Android Bitmap implementation or actual capture.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/android-app/app/src/main/java/com/firangi/agent/core/image/ImageGeometry.kt" \
  "$root/tests/host_kotlin/ImageGeometryHostCheck.kt" -include-runtime -d "$tmp/image.jar"
"$java" -jar "$tmp/image.jar"
