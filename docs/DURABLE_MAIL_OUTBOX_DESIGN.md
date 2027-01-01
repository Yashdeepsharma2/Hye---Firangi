# Proposed durable mail outbox and recovery boundaries

**Synthetic state prototype only; no usable outbox, durable recovery worker,
or provider delivery verification is implemented.** The current process-local queue can lose jobs on
restart and SMTP acceptance is not inbox delivery. Do not enable a new delivery
path or assume this document is an operational runbook. Security/privacy review,
key custody, real provider behavior, incident ownership and a rollout decision
are prerequisites.

## Scope and invariants

- Treat signup, resend, password reset, owner login, session transfer and alerts
  separately: their eligibility, generation, expiry, identity and recovery
  semantics differ. Current auth state changes and queue submission are not
  atomic; do not silently change API responses or claim an email was delivered.
- On a transaction-capable database, an eligible state transition and a uniquely
  identified outbox intent should commit in the same majority-acknowledged
  transaction. Failed or uncertain commit must not be interpreted as rollback.
  Transaction callback retries must not emit SMTP or other external effects.
  An idempotency identifier must be bound to purpose/account/generation and
  atomically unique; do not put an email address, code or token into logs or IDs.
- The verifier presently stores a keyed digest rather than recoverable codes.
  A durable sender would need recoverable message material until dispatch:
  that changes the threat model. Before implementing, establish an independently
  reviewed encryption-at-rest design using established libraries and a managed
  key, least-privilege sender access, rotation/backup/revocation, bounded retention
  and breach response. Never store raw codes or recipient information in logs,
  metrics, traces or error messages. Encryption does not protect against an
  authorized or compromised worker. If keys are unavailable, fail closed.
- Expiry, revoked accounts, changed sessions, superseded generations and manual
  cancellation must invalidate eligibility; TTL deletion is asynchronous and not
  the check. Even after a worker checks, a newer challenge can be created or the
  message can be delayed. The verifier must reject stale codes; an already handed
  off email cannot be recalled. User guidance must not imply that the newest
  arrival necessarily contains the valid code.

## Payload-free transition experiment

`backend-api/tools/outbox_state_experiment.py` is excluded from the runtime
container and is not imported by application code. It stores only random IDs,
state, expiration and a lease token; it has no addresses, messages, OTPs,
encryption, auth flow integration, worker, scheduling, provider budget, SMTP or
send operation. Its synthetic enqueue requires a caller-provided transaction;
claim and transition operations use majority writes, server time, strict scalar
type predicates, bounded expiry and lease tokens. A `sending` record is never
reclaimed automatically and may be marked terminal `unknown` by its claimant.
A timeout/cancellation is an unknown outcome, not a failed write or permission
to dispatch. This experiment does not itself make a safe outbox or guarantee
exactly-once delivery. Do not use it with real accounts, production data or mail.

Tests include fake-driver validation and disposable-replica transaction,
concurrent-claim/begin/finish, stale-lease, malformed-state and terminal-unknown
scenarios. The replica job in [manual run #53116418781](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53116418781)
passed with no skipped backend cases at `f039d66`. It uses an isolated
single-node replica: response loss is injected after a successful database call,
and abrupt worker exits are synthetic and do not perform a send. These tests do
not prove real network partitions, replica election behavior for this prototype,
worker pauses around external sends, key management, provider semantics or actual
business-state consistency. A future implementation needs
independently reviewed payload protection, purpose-specific eligibility,
retention, controlled integration and the acceptance checks below.

## Candidate state transitions, not exactly-once SMTP

`pending` → `claimed` → `sending` → `accepted` / `rejected` / `unknown`.
Expiry or explicit cancellation may retire an unsent intent; define terminal
retention and minimization before implementation. A claim uses an unpredictable
unique fencing token and database time. Reclaiming an expired `claimed` item is
safe only if the atomic transition to `sending` also checks the still-current
claim token and unexpired lease. A paused old claimant must fail that transition.
Lease expiry alone is not a network-send fence.

The `sending` transition must be majority committed **before** an external SMTP
attempt. A crash or timeout after that point is an **unknown** outcome, including
when the worker may not actually have connected. A stale `sending` item must not
be automatically resent just because a lease expires: the old worker may resume,
or the provider may already have accepted the message. SMTP acceptance is not
inbox delivery and SMTP does not provide a proven exactly-once guarantee here.
Definitive pre-send connection failure or explicit temporary rejection may permit
a bounded retry only after the outcome is safely recorded and the existing
per-attempt send budget and eligibility checks are repeated. If it is ambiguous
whether bytes or DATA were accepted, do not label it a safe retry. Never attempt
to roll back a committed newer OTP or reactivate an older generation to fix mail.

Cancellation/shutdown, network partitions, failover, lost responses and a paused
worker may all leave uncertainty. Manual reconciliation must use an approved
provider-specific process with restricted access, independent verification and
no exposure of codes or addresses in tickets. A user-initiated new challenge,
subject to the flow's existing cooldown, eligibility, expiration and shared
limits, may recover some cases; it is not guaranteed delivery or account recovery.
Provider bounces, alerts with no user-visible resend, and compromised-mailbox
cases need their own procedures. Never turn off owner 2FA as a delivery fallback.

## Acceptance tests before implementation can be enabled

1. Validate schema/index migration, bounded storage and retention; fail closed on
   malformed fields, unknown key version, expired/superseded challenge and
   missing majority. Exercise migrations and rollback on isolated data only.
2. Use real disposable multi-node MongoDB plus test workers to cover concurrent
   claims, stale tokens, lease expiry, callback retry, timeouts and lost commit
   responses. Kill/pause workers before and after each persistent transition,
   during SMTP DATA and after acceptance. Assert no blind retry of unknown sends.
   A planned election alone is not a partition or durability proof.
3. Exercise each actual auth flow end-to-end with synthetic accounts and a
   scripted STARTTLS SMTP server: cooldowns, attempt budgets, delayed/old code
   rejection, expiry, shutdown and uncertain response. Verify no code/recipient
   leakage through logs, exceptions, test artifacts or metrics.
4. With an explicitly approved provider account and controlled inbox, test
   real deliverability, rejection, bounce handling, quotas and operator recovery;
   do not use production accounts or secrets in CI. Verify alerting, retention,
   key rotation and restoration with independent security/privacy review.

Until those controls and the durable implementation exist, task 31 and the
full operational recovery task 32 remain open. See `MAIL_SEND_BUDGET.md`,
`BREVO_SMTP_TEMPLATES.md` and each auth-flow document for current behavior.
