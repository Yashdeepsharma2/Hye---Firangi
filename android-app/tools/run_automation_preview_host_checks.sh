#!/usr/bin/env bash
# Pure synthetic inputs only: no accessibility services, gestures, OCR or Android device.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
compiler="${KOTLINC:-kotlinc}"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$compiler" "$root"/android-app/app/src/main/java/com/firangi/agent/automation/*.kt \
  "$root/tests/host_kotlin/AutomationPreviewHostCheck.kt" -include-runtime -d "$tmp/preview.jar"
"$java" -Dfile.encoding=UTF-8 -jar "$tmp/preview.jar" > "$tmp/out"
python3 - "$tmp/out" <<'PY'
import json,sys
with open(sys.argv[1], encoding='utf-8') as stream:
    data=json.loads(stream.readline())
    assert data['nodes'][1]['label'] == 'Say "hi"\nनमस्ते 😀'
    assert 'label' not in data['nodes'][2]
    assert data['nodes'][3]['sensitive'] is True
    print(stream.readline().strip())
PY
