#!/usr/bin/env bash
# Compile-only, not an Android Gradle, device, bitmap output or privacy test.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
: "${ANDROID_JAR:?Set ANDROID_JAR to an Android platform android.jar}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" -classpath "$ANDROID_JAR" "$root/android-app/app/src/main/java/com/firangi/agent/core/image/ImageGeometry.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/image/BitmapPreparer.kt" -d "$tmp/image.jar"
echo 'Bitmap source type-checked against supplied API jar (no Android runtime).'
