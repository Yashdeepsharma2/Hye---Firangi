#!/usr/bin/env bash
# Synthetic Android API stubs only; no actual system activity, OS permission or device.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${KOTLINC:-kotlinc}" \
  "$root/tests/host_kotlin/android_local_command_fakes/android/content/Content.kt" \
  "$root/tests/host_kotlin/android_local_command_fakes/android/os/BatteryManager.kt" \
  "$root/tests/host_kotlin/android_local_command_fakes/android/provider/Providers.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/LocalCommands.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/LocalCommandExecutor.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/core/safety/CooperativeStopRegistry.kt" \
  "$root/android-app/app/src/main/java/com/firangi/agent/voice/FlashlightSession.kt" \
  "$root/tests/host_kotlin/LocalCommandExecutorFakeCheck.kt" -include-runtime -d "$tmp/local.jar"
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dfile.encoding=UTF-8 -jar "$tmp/local.jar"
