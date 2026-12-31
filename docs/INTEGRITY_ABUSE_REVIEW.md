# Internal engineering review: integrity-report abuse controls

This is a source-level review of an experimental metadata-check endpoint and its existing tests. It is not an independent security assessment, penetration test, app attestation, deployed edge review, provider-delivery test or approval to use real accounts. See [INTEGRITY_BACKEND.md](INTEGRITY_BACKEND.md).

## Observed controls and limits

- The challenge and check routes require a current user session and use separate shared MongoDB-backed per-client-IP and per-account rate-limit policies. The launcher defaults to **not** trusting proxy headers; a deployment that changes proxy settings must explicitly establish and verify its trust boundary. The in-process peer tests do not certify any deployed proxy or prevent distributed abuse.
- A challenge is time-limited and bound to the authenticated session, and a check consumes it before evaluating client claims. A missing, mismatched, expired or already-consumed challenge is rejected; an uncertain write outcome is not proof of non-consumption. An authenticated client can still submit misleading claims, and these checks do not establish that an app or device is genuine.
- Published metadata comparison and locally reported signals are untrusted. A metadata match explicitly reports `attested=false`; it does not create an integrity grant or replace server-side authorization. A rejected report denies this check, not every future request, and must not automatically trigger bans. False positives can affect legitimate users and support operations.
- The rejection event is stored with a coarse reason, version, timestamp and pseudonymous subject; the writer avoids raw client evidence in that event. Data minimization, linkability, retention and legacy-field limitations are assessed separately in [INTEGRITY_EVENT_PRIVACY_REVIEW.md](INTEGRITY_EVENT_PRIVACY_REVIEW.md).
- Repeated rejection alerts are best effort and subject to per-subject and global shared limits. Counting, limiter updates, event insertion and mail queueing are not one transaction; failures, concurrent reports, quota exhaustion or a lost in-memory queue can suppress or delay an alert. A sent/queued alert is neither proof of tampering nor guaranteed real delivery. The mailbox and provider introduce separate privacy and retention risks.

## Evidence and remaining work

Disposable replica tests cover concurrent single-use challenge consumption, selected rate-limit and planned-election behavior, and shared alert throttles with fake mail. They do not establish production resilience, account-creation or distributed-abuse costs, edge protections, multi-region behavior, partitions, live Brevo delivery or capacity. An authenticated malicious account or a faulty client can generate reports; evaluate volume, costs, false positives, support impact and failure modes before deployment.

An authorized owner must separately define and verify production edge policies, trusted proxies, per-account/IP and provider budgets, monitoring without sensitive data, alert routing, thresholds, escalation, incident response and human appeal/recovery. Independent security/privacy review and realistic load/abuse tests remain open. Do not expose an administrative mutation or use a client flag or metadata match as authorization on the strength of this review.
