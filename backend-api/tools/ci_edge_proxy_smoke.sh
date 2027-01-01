#!/usr/bin/env bash
# Isolated CI-only Docker network, synthetic upstream and loopback-only port.
set -euo pipefail
cd "$(dirname "$0")/../.."
image='nginx:1.27-alpine@sha256:65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10'
cleanup() {
  docker rm -f firangi-edge-proxy firangi-edge-upstream >/dev/null 2>&1 || true
  docker network rm firangi-edge-test >/dev/null 2>&1 || true
}
trap cleanup EXIT
stage=cleanup
trap 'echo "::error title=Synthetic edge fixture::Failure during $stage" >&2' ERR
cleanup
stage=network
docker network create firangi-edge-test >/dev/null
stage=upstream
docker run -d --name firangi-edge-upstream --network firangi-edge-test --network-alias backend \
  -v "$PWD/backend-api/tools/edge_test_upstream.py:/fixture.py:ro" \
  python:3.11-slim python /fixture.py >/dev/null
stage=nginx-config-validation
docker run --rm --network firangi-edge-test \
  -v "$PWD/deploy/edge/nginx.conf:/etc/nginx/nginx.conf:ro" \
  --entrypoint nginx "$image" -t
stage=nginx-start
docker run -d --name firangi-edge-proxy --network firangi-edge-test -p 127.0.0.1:18081:8080 \
  -v "$PWD/deploy/edge/nginx.conf:/etc/nginx/nginx.conf:ro" \
  --entrypoint nginx "$image" -g 'daemon off;' >/dev/null
stage=proxy-behavior
python3 backend-api/tools/ci_edge_proxy_checks.py
