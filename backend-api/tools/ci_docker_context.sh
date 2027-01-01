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
printf 'synthetic\n' > "$tmp/app/core/__pycache__/cache.py"
for path in .env .env.production credentials.json app/core/.env.production app/core/secret.pem app/core/data.json tests/leak.py tools/leak.py; do
  printf 'synthetic only\n' > "$tmp/$path"
done
cat > "$tmp/Dockerfile" <<'DOCKERFILE'
FROM python:3.11-slim
COPY . /context/
RUN python -c 'from pathlib import Path; p=Path("/context"); good=["requirements.txt","app/main.py","app/core/module.py"]; bad=[".env",".env.production","credentials.json","app/core/.env.production","app/core/secret.pem","app/core/data.json","app/core/__pycache__/cache.py","tests/leak.py","tools/leak.py"]; assert all((p/x).is_file() for x in good), "required context source missing"; assert not any((p/x).exists() for x in bad), "disallowed synthetic file in build context"'
DOCKERFILE
docker build --tag "$image" "$tmp"
echo '::notice title=Docker context filter::Synthetic allow/deny cases passed; not a secret scan or deployment verification.'
