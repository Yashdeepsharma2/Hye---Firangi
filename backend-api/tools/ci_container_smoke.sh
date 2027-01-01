#!/usr/bin/env bash
# Development-only isolated Docker verification. No account credentials or real data.
set -euo pipefail
cd "$(dirname "$0")/../.."

docker compose -p firangici config --quiet
docker build --tag firangi-ci-backend:local backend-api
docker compose -p firangici up -d mongo
python3 - <<'PY'
import subprocess, time
for attempt in range(60):
    result = subprocess.run(["docker", "compose", "-p", "firangici", "exec", "-T", "mongo", "mongosh", "--quiet", "--eval", "db.adminCommand({ping:1}).ok"], capture_output=True, text=True)
    if result.returncode == 0 and result.stdout.strip() == "1":
        break
    time.sleep(1)
else:
    raise SystemExit("Disposable MongoDB did not become ready")
PY
# Supply only the minimal synthetic document needed by the health endpoint.
docker compose -p firangici exec -T mongo mongosh --quiet --eval 'db.getSiblingDB("firangi").app_settings.insertOne({_id:"global",maintenance:false})'
docker run -d --name firangi-ci-api --network firangici_default --network-alias backend -p 127.0.0.1:18000:8000 \
  -e MONGO_URI=mongodb://mongo:27017/firangi firangi-ci-backend:local
[ "$(docker inspect --format '{{.Config.User}}' firangi-ci-api)" = '10001:10001' ]
[ "$(docker exec firangi-ci-api id -u)" = '10001' ]
# Verify the running server received the explicit socket-peer policy, not just Dockerfile text.
docker exec firangi-ci-api python -c 'from pathlib import Path; assert b"--no-proxy-headers" in Path("/proc/1/cmdline").read_bytes().split(b"\0")'
docker exec firangi-ci-api python -m pip check
python3 - <<'PY'
import json, time, urllib.error, urllib.request
url = "http://127.0.0.1:18000/health"
for _ in range(60):
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            data = json.load(response)
            if data.get("status") == "ok" and response.headers.get("Cache-Control") == "no-store":
                break
    except (OSError, urllib.error.URLError, ValueError):
        pass
    time.sleep(1)
else:
    raise SystemExit("Disposable backend health endpoint did not become ready")
PY
# Exercise the reference proxy with the actual disposable API, not only a fake.
# Both ingress ports bind to loopback; this is not a production deployment.
docker run -d --name firangi-ci-edge --network firangici_default -p 127.0.0.1:18082:8080 \
  -v "$PWD/deploy/edge/nginx.conf:/etc/nginx/nginx.conf:ro" --entrypoint nginx \
  nginx:1.27-alpine@sha256:65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10 \
  -g 'daemon off;' >/dev/null
python3 - <<'PYCODE'
import json, time, urllib.error, urllib.request
for _ in range(50):
    try:
        with urllib.request.urlopen("http://127.0.0.1:18082/health", timeout=3) as response:
            data = json.load(response)
            if (data.get("status") == "ok" and response.headers.get_all("Cache-Control") == ["no-store"]
                    and response.headers.get_all("Pragma") == ["no-cache"]):
                break
    except (OSError, urllib.error.URLError, ValueError):
        pass
    time.sleep(0.2)
else:
    raise SystemExit("Synthetic proxy did not serve healthy API with no-store")
PYCODE
# Unavailability must fail closed; a healthy result from a stale connection is not sufficient.
docker compose -p firangici stop mongo
python3 - <<'PY'
import time, urllib.error, urllib.request
for url in ("http://127.0.0.1:18000/health", "http://127.0.0.1:18082/health"):
    for _ in range(20):
        try:
            with urllib.request.urlopen(url, timeout=5):
                pass
        except urllib.error.HTTPError as exc:
            if (exc.code == 503 and exc.headers.get_all("Cache-Control") == ["no-store"]
                    and exc.headers.get_all("Pragma") == ["no-cache"]):
                break
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(1)
    else:
        raise SystemExit("Backend or proxy did not report no-store 503 after MongoDB stopped")
print("::notice title=Real API proxy test::Disposable API through reference proxy returned no-store 200 and Mongo-unavailable 503; not production proof.")
PY
