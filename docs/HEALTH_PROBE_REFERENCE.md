# One-shot health probe — reference, not deployed monitoring

`backend-api/tools/health_probe.py` is an opt-in, one-shot checker for the
existing `/health` endpoint. It is not automatically operated by the API,
container, CI or a scheduler (CI only runs synthetic test invocations), and does
not itself send alerts, retry or maintain incident state.
A separate opt-in watcher with a generic webhook is described in
`HEALTH_WATCH_REFERENCE.md`. No hosting provider, real webhook, escalation owner,
SLO or operational monitoring has been configured or verified. Tasks 62 and 63
remain open until real monitoring and alerting are deployed and tested.

A trusted operator sets `FIRANGI_HEALTH_URL` to the exact HTTPS `/health` URL in
a controlled environment, then runs the tool using Python 3.11+. Do not put
credentials, tokens, email addresses or other secrets in the URL, command line,
stdout or logs. Credentials, query strings, fragments, redirects and non-health
paths are rejected. HTTP is allowed only for a **literal loopback IP** with the
explicit `--allow-loopback-http` flag, intended exclusively for disposable tests.
The tool does not honor ambient proxy settings; it uses normal system TLS
certificate and hostname verification and does not follow redirects. It is not an
API or an SSRF defense: do not allow untrusted users to control its target or the
host's DNS/network environment.

The tool emits a single fixed JSON event with only a result label and returns:

| Result | Exit | Interpretation |
|---|---:|---|
| `healthy` | 0 | HTTP 200, expected JSON, `status=ok` and `maintenance=false`. |
| `unavailable` | 1 | Network/TLS/error status, malformed/oversized response or inconsistent status. |
| `maintenance` | 2 | HTTP 200 with matching `status=maintenance` and `maintenance=true`. |
| `misconfigured` | 3 | Missing or disallowed target. |

A supervisor should monitor the checker itself, distinguish planned
maintenance from outages and configuration errors, define alert grouping,
debouncing and escalation, and test alert delivery and recovery. Do not route
raw target URLs, JSON bodies or exception strings into alerts. Normal argparse
usage errors may write usage information to stderr, so never place secrets in
command arguments. A 5-second socket timeout and 4096-byte response cap limit
some failure modes, but DNS resolution and slow streams may exceed five seconds;
use an external process-level deadline. A local timeout does not cancel any
already-issued server/database work.

A healthy result means only that this endpoint answered with valid status at that
instant. It does not establish app availability in all regions, secure TLS
termination through every layer, mail delivery, model availability, quota,
billing, backup, failover readiness or an active end-user session. `/health` is
not authorization. Monitoring must itself be protected from spoofing, excessive
requests and credential leakage; expose health only under an approved policy.

Local tests use actual loopback HTTP and exercise valid/malformed JSON, status
mapping, redirects, body size, network failures, disabled proxies and URL
validation. A synthetic local HTTPS test uses a disposable test certificate to
check untrusted, trusted and hostname-mismatched cases. These tests do **not**
verify the real hosting certificate/deployment, alert delivery, external
monitors, clock or network failures, process supervision or incident response.

Hosted manual run [#53109673875](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53109673875) passed these synthetic tests and all CI jobs. It did not exercise a deployed monitor or alert delivery.
