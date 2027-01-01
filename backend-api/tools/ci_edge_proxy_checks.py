"""Exercise only the synthetic loopback-bound CI edge, never a deployment."""
import json
import subprocess
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:18081"
CANARY = "synthetic-private-query-marker"


def request(path, *, data=None, headers=None):
    req = urllib.request.Request(BASE + path, data=data, headers=headers or {})
    try:
        response = urllib.request.urlopen(req, timeout=3)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read()


def no_store(headers):
    assert headers.get_all("Cache-Control") == ["no-store"], "cache-control override failed"
    assert headers.get_all("Pragma") == ["no-cache"], "pragma override failed"
    assert headers.get("Expires") is None, "cacheable expiry survived"


for _ in range(50):
    try:
        status, headers, body = request("/ready")
        if status == 200:
            break
    except OSError:
        pass
    time.sleep(0.2)
else:
    raise SystemExit("Synthetic edge did not start")
no_store(headers)

spoof = "203.0.113.20"
status, headers, body = request("/cacheable?probe=" + CANARY, headers={
    "X-Forwarded-For": spoof,
    "X-Real-IP": spoof,
    "X-Forwarded-Host": "attacker.example.invalid",
    "X-Forwarded-Port": "444",
    "Forwarded": 'for="203.0.113.20";host="attacker.example.invalid"',
})
assert status == 200
no_store(headers)
forwarded = json.loads(body)
assert forwarded["X-Forwarded-For"] and spoof not in forwarded["X-Forwarded-For"]
assert forwarded["X-Real-IP"] == forwarded["X-Forwarded-For"]
assert forwarded["X-Forwarded-Host"] is None
assert forwarded["X-Forwarded-Port"] is None
assert forwarded["Forwarded"] is None

status, headers, _ = request("/missing")
assert status == 404
no_store(headers)
status, headers, _ = request("/oversized", data=b"x" * 33000)
assert status == 413
no_store(headers)

# Backend outage is simulated; the edge's own generated 502 must be no-store.
subprocess.run(["docker", "stop", "firangi-edge-upstream"], check=True, stdout=subprocess.DEVNULL)
status, headers, _ = request("/upstream-down")
assert status == 502
no_store(headers)

# Changing X-Forwarded-For must not generate fresh peer buckets. This is a
# bounded, disposable single-peer test, not distributed DoS or load testing.
limited = 0
for n in range(80):
    status, headers, _ = request("/burst", headers={"X-Forwarded-For": "203.0.113." + str(n + 1)})
    if status == 429:
        limited += 1
        no_store(headers)
assert limited > 0, "peer limiter did not trigger"
logs = subprocess.run(["docker", "logs", "firangi-edge-proxy"], check=True,
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
assert CANARY.encode() not in logs.stdout + logs.stderr, "synthetic query leaked in container logs"
print("::notice title=Synthetic proxy checks::No-store 200/404/413/429/502, forwarded-header and peer-limit checks passed; not deployed-edge proof.")
