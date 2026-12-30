#!/usr/bin/env bash
# Exercises the pure capped output stream; Android Bitmap is type-only, not executed.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
: "${ANDROID_JAR:?Set ANDROID_JAR to an Android platform android.jar}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" -classpath "$ANDROID_JAR" "$root/android-app/app/src/main/java/com/firangi/agent/core/image/ImageGeometry.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/image/BitmapPreparer.kt" \
  "$root/tests/host_kotlin/ImageBufferHostCheck.kt" -include-runtime -d "$tmp/image.jar"
"$java" -cp "$tmp/image.jar:$ANDROID_JAR" ImageBufferHostCheckKt
