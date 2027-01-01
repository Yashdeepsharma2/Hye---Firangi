# Optional health watcher and generic webhook

`backend-api/tools/health_watch.py` is an **opt-in, separate process**, not
automatically operated by the app, Docker Compose, CI or a scheduler (CI only
runs synthetic test invocations). It can send a minimal fixed JSON event to a generic HTTPS webhook based on the existing health probe.
No production platform, webhook service, alert route, on-call recipient, incident
owner, scheduling or external monitor is configured. This reference is not an
operational uptime guarantee; tasks 62 and 63 remain open until deployed and
independently verified in the actual environment.

## Configuration and data

A trusted operator configures `FIRANGI_HEALTH_URL` (exact HTTPS `/health`),
`FIRANGI_ALERT_URL` (HTTPS endpoint path, without username, password, query or
fragment) and optionally `FIRANGI_ALERT_BEARER` for an Authorization header.
Use a controlled secret store and restricted process/service permissions. The
webhook URL path and environment itself can contain sensitive capability
information: don't put them in command arguments, tickets, shell history, logs
or chat. Environment variables are accessible to privileged processes and may be
exposed by platform diagnostics; assess your hosting platform's secret handling.
Only a trusted administrator may configure either URL: these tools are not an
SSRF defense and do not protect against malicious DNS, network policy or a
misconfigured endpoint. Do not provide a token to an untrusted endpoint.

The only event payload is `{"event":"firangi_health_status","state":"..."}`
with state `healthy`, `unavailable` or `maintenance`. Standard output contains
only fixed state/delivery labels, not URLs, tokens, bodies or exception text.
The receiving service and infrastructure can still log paths, client IPs or
headers; review their retention and privacy independently. A receiver must be
explicitly configured to understand this generic JSON; this tool does not claim
interoperability with any particular provider. No application user data is sent.

HTTPS uses normal system certificate and hostname verification. The watcher
ignores ambient HTTP proxy settings and does not follow redirects. Plain HTTP is
rejected except for a literal loopback IP with explicit
`--allow-loopback-http`, exclusively for disposable tests. Webhook paths are
restricted to unencoded ASCII letters, digits, `/`, `_`, `.`, `~` and `-`;
some provider URLs may not be compatible. The optional token must be printable
ASCII without whitespace. No secrets are accepted in command arguments.

## State, delivery and failure semantics

With no flags the process polls at a 30-second interval (configurable from 10 to
3600 seconds). The in-memory state machine raises an `unavailable` transition
after **three consecutive** unavailable samples, a `healthy` recovery after
**two consecutive** healthy samples, and a `maintenance` transition after one
matching sample. Initial healthy observations establish a baseline without a
recovery alert. A status transition is sent once per process state; there is no
persistent state, shared lock, leader election, alert grouping or cooldown across
processes. A restart or multiple watchers can duplicate alerts, and a restarted
watcher can miss a short outage. A slow probe or webhook adds to the interval.

`--once` makes one observation and sends an event immediately for `unavailable`
or `maintenance`; it sends nothing for `healthy`. Repeated invocations can flood
a receiver. Exit codes are 0 healthy, 1 unavailable, 2 maintenance, 3 invalid
configuration/arguments, and 4 delivery or watcher failure. A long-running
process normally continues until stopped; an unsuccessful delivery exits 4 so an
independent supervisor can detect monitor failure. Observe the watcher itself,
including missing heartbeat, termination and absent output. Do not assume a
watcher restart is harmless: it can duplicate an already accepted notification.

Webhook result `accepted` means only an HTTP 2xx response, not confirmed delivery
to a human. `rejected` means an HTTP 4xx was received, not proof of zero side
effects. `unknown` includes redirect, timeout, connection loss and server error;
the webhook may already have processed the event. The watcher does **not**
automatically retry failed/uncertain sends. An external operational process must
handle alert failure, deduplication, escalation and recovery without assuming
exactly-once delivery. Automatic supervisor restarts can themselves cause retries
or duplicates. Planned maintenance should not automatically page an on-call
operator unless the actual receiver policy is configured to do so.

The five-second network setting is a socket timeout, not a hard total deadline:
DNS and slow streams may take longer. Use separately supervised process-level
deadlines and ensure a timeout does not get interpreted as cancellation of work
already accepted by the receiver. A healthy endpoint only proves a specific
health response at one instant, not mail, billing, backups, provider availability,
TLS configuration in every region or the safety of user sessions.

## Evidence and remaining work

Tests run synthetic loopback HTTP webhooks and disposable local HTTPS certificates
to exercise multi-sample outage/recovery, threshold/reset behavior, fixed payloads,
certificate/hostname validation, bad configuration, redirects, 4xx/5xx and lost
responses, no implicit retries and sanitized output. They do not test a real
webhook provider, paging, uptime coverage, OS supervision, partitions, production
TLS/DNS, notification spam resistance at scale, or incident response. See
`panding.md` for hosted-run evidence and remaining deployment work.

Hosted manual [#53114157760](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53114157760) passed the initial synthetic watcher tests and all CI jobs. Push [#53114211784](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53114211784) additionally passed a multi-sample real-loopback outage/recovery test. Neither run sent a real provider alert.
