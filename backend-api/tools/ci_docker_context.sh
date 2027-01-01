#!/usr/bin/env bash
# Test Docker's actual context filter, using exclusively synthetic files.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
tmp="$(mktemp -d)"
image="firangi-ci-context-test:local"
cleanup() {
  docker image rm "$image" >/dev/null 2>&1 || true
  rm -rf "$tmp"
}
trap cleanup EXIT
mkdir -p "$tmp/app/core/__pycache__" "$tmp/tests" "$tmp/tools"
cp "$root/backend-api/.dockerignore" "$tmp/.dockerignore"
printf 'synthetic\n' > "$tmp/requirements.txt"
printf 'synthetic\n' > "$tmp/app/main.py"
printf 'synthetic\n' > "$tmp/app/core/module.py"
# Demonstrate that unknown extensions in the app tree are NOT protected.
printf 'synthetic\n' > "$tmp/app/core/not-a-secret.txt"
printf 'synthetic\n' > "$tmp/app/core/__pycache__/cache.py"
for path in .env .env.production credentials.json app/core/.env.production app/core/secret.pem app/core/data.json tests/leak.py tools/leak.py; do
  printf 'synthetic only\n' > "$tmp/$path"
done
cat > "$tmp/Dockerfile" <<'DOCKERFILE'
FROM python:3.11-slim
COPY . /context/
DOCKERFILE
if ! docker build --tag "$image" "$tmp"; then
  echo '::error title=Docker context test::Synthetic context image did not build'
  exit 1
fi
# Paths are fixed synthetic fixture names, never real deployment data.
docker run --rm "$image" python -c '
from pathlib import Path
p=Path("/context")
good=["requirements.txt","app/main.py","app/core/module.py","app/core/not-a-secret.txt"]
bad=[".env",".env.production","credentials.json","app/core/.env.production","app/core/secret.pem","app/core/data.json","app/core/__pycache__/cache.py","tests/leak.py","tools/leak.py"]
errors = ["missing "+x for x in good if not (p/x).is_file()] + ["unexpected "+x for x in bad if (p/x).exists()]
for error in errors: print("::error title=Docker context test::"+error)
raise SystemExit(bool(errors))
'
echo '::notice title=Docker context filter::Synthetic allow/deny cases passed; not a secret scan or deployment verification.'
