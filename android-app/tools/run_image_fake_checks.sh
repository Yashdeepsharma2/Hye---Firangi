#!/usr/bin/env bash
# Fake Android Bitmap only, no real graphics, capture, image codec or device execution.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root/tests/host_kotlin/android_image_fakes/Bitmap.kt" \
  "$root/tests/host_kotlin/ImageFakeHostCheck.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/image/ImageGeometry.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/image/BitmapPreparer.kt" \
  -nowarn -include-runtime -d "$tmp/image.jar"
"$java" -jar "$tmp/image.jar"
