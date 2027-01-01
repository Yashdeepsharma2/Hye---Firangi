#!/usr/bin/env bash
# Isolated, synthetic-only prod-flavor build. No release credentials or publishing.
set -Eeuo pipefail
# This workflow uses only public synthetic values; show the failing script
# line, not expanded arguments, to make isolated CI fixture failures actionable.
trap 'status=$?; echo "::error title=Synthetic release fixture::Failure at script line ${LINENO} (status ${status})"' ERR
: "${ANDROID_HOME:?Android SDK required}"
: "${SYNTHETIC_WORK:?Disposable output directory required}"
mkdir -p "$SYNTHETIC_WORK"
probe=app/src/main/res/values/firangi_ci_probe.xml
[[ ! -e "$probe" ]] || { echo 'Unexpected probe path' >&2; exit 1; }
emulator_pid=''
cleanup() {
    rm -f "$probe"
    if [[ -n "$emulator_pid" ]]; then
        "$ANDROID_HOME/platform-tools/adb" emu kill >/dev/null 2>&1 || kill "$emulator_pid" 2>/dev/null || true
        # adb returns before the emulator has necessarily stopped writing its
        # AVD. Wait for process exit before deleting the temporary directory.
        for _ in $(seq 1 20); do
            kill -0 "$emulator_pid" 2>/dev/null || break
            sleep 1
        done
        kill -KILL "$emulator_pid" 2>/dev/null || true
        wait "$emulator_pid" 2>/dev/null || true
    fi
    rm -rf "$SYNTHETIC_WORK"
}
trap cleanup EXIT

# Assert the existing production guard refuses empty network/integrity config.
# Capture logs in runner temp only; never expose any supplied config or keys.
for task in validateReleaseNetworkConfig validateReleaseIntegrity; do
    if ./gradlew ":app:$task" --no-daemon --console=plain > "$SYNTHETIC_WORK/$task.log" 2>&1; then
        echo "::error title=Synthetic release::Expected $task to reject missing config"
        exit 1
    fi
done
grep -q 'Release requires a valid HTTPS origin' "$SYNTHETIC_WORK/validateReleaseNetworkConfig.log"
grep -q 'Release requires verified signer' "$SYNTHETIC_WORK/validateReleaseIntegrity.log"

# A fresh throwaway key signs only this fixture. Its fixed password is not a secret.
keytool -genkeypair -alias fixture -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=Firangi Synthetic CI Only' \
    -keystore "$SYNTHETIC_WORK/test-only.p12" -storetype PKCS12 -storepass testonly123 -keypass testonly123 >/dev/null 2>&1
cert=$(keytool -exportcert -alias fixture -keystore "$SYNTHETIC_WORK/test-only.p12" -storepass testonly123 2>/dev/null | sha256sum | cut -d' ' -f1)
[[ "$cert" =~ ^[0-9a-f]{64}$ ]]
# App resources are modified only on this runner, then removed on exit. An
# unreferenced string must be present in debug but removed in shrunken release.
printf '%s\n' '<resources><string name="firangi_ci_unused_probe">firangi_ci_synthetic_unreferenced_value_7811</string></resources>' > "$probe"
common=(
    '-PfirangiApiBaseUrl=https://example.com'
    '-PfirangiApiPinPrimary=sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='
    '-PfirangiApiPinBackup=sha256/AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE='
    "-PfirangiSignerSha256=$cert"
    '-PfirangiOfficialApkUrl=https://github.com/example/project/releases/download/v1/app.apk'
)
zero=$(printf '%064d' 0)
run_build() {
    local log="$SYNTHETIC_WORK/build.log" status
    set +e
    ./gradlew "$@" --no-daemon --console=plain > "$log" 2>&1
    status=$?
    set -e
    if [[ "$status" -ne 0 ]]; then
        python3 tools/annotate_build_errors.py "$log"
        # R8's missing-class diagnostics are public class names, not user data.
        python3 - "$log" <<'PYR8'
from pathlib import Path
import sys
for line in Path(sys.argv[1]).read_text(errors="replace").splitlines():
    if "Missing class " in line or "Missing classes detected" in line:
        safe = "".join(c if c.isprintable() else " " for c in line)[:400].replace("%", "%25")
        print("::error title=Synthetic R8 diagnostic::" + safe)
PYR8
        # This job has only public placeholder configuration and a throwaway key.
        # Print the short Gradle failure section for debugging, without commands.
        python3 - "$log" <<'PYLOG'
from pathlib import Path
import sys
lines = Path(sys.argv[1]).read_text(errors="replace").splitlines()
for i, line in enumerate(lines):
    if line == "* What went wrong:":
        for detail in lines[i + 1:i + 9]:
            if detail.startswith("* Try:") or detail.startswith("* Exception is:"):
                break
            detail = "".join(c if c.isprintable() else " " for c in detail)[:300]
            if detail.strip():
                print("::error title=Synthetic Gradle failure::" + detail.replace("%", "%25"))
        break
PYLOG
        exit "$status"
    fi
}
run_build :app:assembleProdDebug :app:assembleProdRelease "${common[@]}" "-PfirangiDexSha256=$zero"
unsigned=app/build/outputs/apk/prod/release/app-prod-release-unsigned.apk
debug=app/build/outputs/apk/prod/debug/app-prod-debug.apk
test -f "$unsigned" && test -f "$debug"
dex=$(python3 tools/apk_evidence.py "$unsigned" | python3 -c 'import json,sys; print(json.load(sys.stdin)["dex_sha256"])')
[[ "$dex" =~ ^[0-9a-f]{64}$ ]]
run_build :app:assembleProdRelease "${common[@]}" "-PfirangiDexSha256=$dex"
python3 tools/inspect_synthetic_release.py "$unsigned" "$cert" "$dex" app/build/outputs/mapping/prodRelease/mapping.txt

# Shrinking check uses a synthetic unreferenced value; it says nothing about
# every resource or runtime path. No production data is used.
"$ANDROID_HOME/build-tools/35.0.0/aapt2" dump resources "$debug" > "$SYNTHETIC_WORK/debug-resources.txt"
"$ANDROID_HOME/build-tools/35.0.0/aapt2" dump resources "$unsigned" > "$SYNTHETIC_WORK/release-resources.txt"
grep -q 'firangi_ci_synthetic_unreferenced_value_7811' "$SYNTHETIC_WORK/debug-resources.txt"
if grep -q 'firangi_ci_synthetic_unreferenced_value_7811' "$SYNTHETIC_WORK/release-resources.txt"; then
    echo '::error title=Synthetic release::Unused probe survived resource shrinking'
    exit 1
fi
python3 tools/inspect_synthetic_manifest.py app/build/intermediates/merged_manifests/prodRelease/processProdReleaseManifest/AndroidManifest.xml

"$ANDROID_HOME/build-tools/35.0.0/apksigner" sign --ks "$SYNTHETIC_WORK/test-only.p12" --ks-key-alias fixture \
    --ks-pass pass:testonly123 --key-pass pass:testonly123 --out "$SYNTHETIC_WORK/synthetic.apk" "$unsigned"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose --print-certs "$SYNTHETIC_WORK/synthetic.apk" > "$SYNTHETIC_WORK/signature.txt"
grep -qi "Signer #1 certificate SHA-256 digest: $cert" "$SYNTHETIC_WORK/signature.txt"
python3 tools/inspect_synthetic_release.py "$SYNTHETIC_WORK/synthetic.apk" "$cert" "$dex" app/build/outputs/mapping/prodRelease/mapping.txt

# Install solely on a fresh x86_64 API-35 CI emulator and verify a normal app
# screen appears rather than integrity lockout. Test app makes no API call.
test -e /dev/kvm
sudo chmod a+rw /dev/kvm
export ANDROID_AVD_HOME="$SYNTHETIC_WORK/avds"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | "$ANDROID_HOME/cmdline-tools/latest/bin/avdmanager" create avd --force --name firangi-release-ci \
    --package 'system-images;android-35;google_apis;x86_64' --path "$ANDROID_AVD_HOME/firangi-release-ci.avd" >/dev/null
"$ANDROID_HOME/emulator/emulator" -avd firangi-release-ci -no-window -no-audio -no-boot-anim -no-snapshot \
    -no-metrics -camera-back none -camera-front none -gpu swiftshader_indirect -accel on > "$SYNTHETIC_WORK/emulator.log" 2>&1 &
emulator_pid=$!
adb="$ANDROID_HOME/platform-tools/adb"
timeout 180 "$adb" wait-for-device
for i in $(seq 1 180); do
    [[ "$("$adb" shell getprop sys.boot_completed | tr -d '\r')" == 1 ]] && break
    sleep 1
done
[[ "$("$adb" shell getprop sys.boot_completed | tr -d '\r')" == 1 ]]
"$adb" shell settings put global window_animation_scale 0
"$adb" shell settings put global transition_animation_scale 0
"$adb" install "$SYNTHETIC_WORK/synthetic.apk" >/dev/null
"$adb" shell am start -W -n com.firangi.agent/.MainActivity > "$SYNTHETIC_WORK/start.txt"
grep -q 'Status: ok' "$SYNTHETIC_WORK/start.txt"
found=false
for i in $(seq 1 30); do
    "$adb" shell uiautomator dump /sdcard/firangi-ui.xml >/dev/null 2>&1 || true
    "$adb" shell cat /sdcard/firangi-ui.xml > "$SYNTHETIC_WORK/ui.xml" 2>/dev/null || true
    if grep -q 'text="Sign in"' "$SYNTHETIC_WORK/ui.xml"; then found=true; break; fi
    if grep -q 'text="App verification unavailable"' "$SYNTHETIC_WORK/ui.xml"; then
        echo '::error title=Synthetic release::Fixture reached integrity lockout instead of sign-in'
        break
    fi
    sleep 2
done
[[ "$found" == true ]] || { echo '::error title=Synthetic release::Sign-in screen not observed'; exit 1; }
"$adb" uninstall com.firangi.agent >/dev/null

# Install a real synthetic feature split beside the same base APK. The policy is
# intentionally fail closed: the current digest only covers the base APK.
cat > "$SYNTHETIC_WORK/split-manifest.xml" <<'SPLIT'
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.firangi.agent" split="ci_synthetic" android:versionCode="1"
    android:isFeatureSplit="true">
    <application android:hasCode="false" />
</manifest>
SPLIT
"$ANDROID_HOME/build-tools/35.0.0/aapt2" link --manifest "$SYNTHETIC_WORK/split-manifest.xml" \
    -I "$ANDROID_HOME/platforms/android-35/android.jar" --min-sdk-version 26 --target-sdk-version 35 \
    -o "$SYNTHETIC_WORK/split-unsigned.apk"
"$ANDROID_HOME/build-tools/35.0.0/zipalign" -f 4 "$SYNTHETIC_WORK/split-unsigned.apk" "$SYNTHETIC_WORK/split-aligned.apk"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" sign --ks "$SYNTHETIC_WORK/test-only.p12" --ks-key-alias fixture \
    --ks-pass pass:testonly123 --key-pass pass:testonly123 --out "$SYNTHETIC_WORK/split.apk" "$SYNTHETIC_WORK/split-aligned.apk"
"$adb" install-multiple "$SYNTHETIC_WORK/synthetic.apk" "$SYNTHETIC_WORK/split.apk" >/dev/null
"$adb" shell pm path com.firangi.agent > "$SYNTHETIC_WORK/split-paths.txt"
grep -q 'split_ci_synthetic.apk' "$SYNTHETIC_WORK/split-paths.txt"
"$adb" shell am start -W -n com.firangi.agent/.MainActivity > "$SYNTHETIC_WORK/split-start.txt"
grep -q 'Status: ok' "$SYNTHETIC_WORK/split-start.txt"
split_blocked=false
for i in $(seq 1 30); do
    "$adb" shell uiautomator dump /sdcard/firangi-split-ui.xml >/dev/null 2>&1 || true
    "$adb" shell cat /sdcard/firangi-split-ui.xml > "$SYNTHETIC_WORK/split-ui.xml" 2>/dev/null || true
    if grep -q 'text="App verification unavailable"' "$SYNTHETIC_WORK/split-ui.xml"; then split_blocked=true; break; fi
    if grep -q 'text="Sign in"' "$SYNTHETIC_WORK/split-ui.xml"; then break; fi
    sleep 2
done
[[ "$split_blocked" == true ]] || { echo '::error title=Synthetic split::Split install did not reach the expected lockout'; exit 1; }
grep -q 'Required verification information is unavailable.' "$SYNTHETIC_WORK/split-ui.xml"
"$adb" uninstall com.firangi.agent >/dev/null
printf '%s\n' '::notice title=Synthetic release fixture::Two-pass test-key APK, R8/native mapping, resource canary, selected manifest boundaries, API 35 sign-in and split lockout passed. Not a real release, attestation or production/device proof.'
