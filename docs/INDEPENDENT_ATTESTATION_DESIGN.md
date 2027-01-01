# Independent attestation: server-verification design (not implemented)

## Status and trust boundary

This is an engineering design for a future, separately reviewed gate. The app
currently has **no independent attestation provider**; its local checks and
self-reported hashes can be forged and must not authorize anything. Existing
`/integrity/check` remains a metadata comparison with `attested=false`, not an
implementation of this design. Agent execution and billing remain disabled.

The candidate is an external attestation service whose responses are verified by
the backend via a supported server-side verification API/SDK, not a boolean,
public digest or decoded token supplied by the app. A possible Android-specific
candidate is Google Play Integrity, subject to confirmed availability, exact
API semantics, distribution method, provider terms, privacy review and project
configuration. This design deliberately does not assert that any provider is
selected, available, trustworthy for every device, privacy-preserving, or
adequate to detect a compromised account or all modified devices. The provider,
server, account/session systems and release metadata are independent trust
roots/operational dependencies and can each fail. The provider must not receive
passwords, session bearer tokens, OTPs, payment details, screen contents or raw
action data merely to support this gate.

## Gate scope

- Apply only to a specifically enumerated sensitive operation after a policy
  decision. Routine sign-in, accessibility, account recovery, deletion and
  emergency-stop paths must not accidentally become inaccessible merely because
  a provider is unavailable. Define and review their own abuse controls.
- An attestation result is a **risk signal**, never a user identity, consent,
  payment confirmation, current entitlement or authorization. A successful
  provider verdict cannot replace a current role/resource/session check, fresh
  confirmation where required, anti-abuse controls or atomic write fences.
- No API should return a reusable bearer-like "attested" capability to the
  client. Do not let reported hashes or local UI checks grant a server verdict.
  Do not automatically ban a user, erase an account, or allege tampering on the
  basis of a failed or missing verdict.

## Request binding and lifecycle

1. The server checks the normal session and request constraints and issues a
   short-lived, unpredictable, single-use challenge for one named operation.
   Store only what is needed to locate and atomically consume the challenge:
   challenge digest, user/session identity and session version, operation type,
   action-bound digest, policy version, creation/expiry and state. Bound sizes,
   rates and the number of outstanding challenges per account and IP. Use the
   server/database clock for expiry; asynchronous TTL is cleanup, not enforcement.
2. The backend constructs a versioned, unambiguous action binding covering the
   challenge, authenticated session/version, operation, authorized resource and
   exact parameters that affect the operation. Use a canonical, length-delimited
   representation, a domain separator and an established library hash; treat
   the hash as a public binding, **not** as a signature or authorization. Only
   the minimal provider-supported binding value is disclosed to the provider.
   Reject ambiguous encodings, unsupported versions, optional-field confusion,
   truncated values and oversized inputs. The client receives the minimal opaque
   value needed for the provider request; it cannot choose or weaken the fields.
3. With an explicit user-visible explanation and whatever platform consent is
   required, the client asks the provider for evidence for that binding and sends
   it only to the backend over the configured authenticated transport. Never
   put evidence or credentials in URLs, logs, analytics, crash reports or UI.
   Client-selected provider endpoints or verification keys are forbidden.
4. The backend retrieves/verifies evidence using the provider's current,
   supported server API/SDK, trusted credentials and strict time/size limits.
   It checks the returned binding, provider project/audience, package and
   approved app-signing identity, approved release/version, issued-at time and
   policy-relevant app/device verdicts against *server-controlled* configuration.
   The precise provider fields, validity windows, distribution/licensing rules,
   version semantics and supported device population must be validated against
   the provider's current documentation and contract before implementation.
   Parsing a token locally without trusted verification is not sufficient.
5. Claim the challenge atomically before invoking the external verifier. At most
   one contender may make the verification attempt. Timeout, crash or unknown
   provider result leaves the challenge unusable: require a new challenge, do
   not replay a possibly consumed one or assume a provider request failed. Use
   bounded per-principal and global budgets so an attacker cannot force unlimited
   verification costs. If durable leases are used to recover abandoned claims,
   a recovered claim must never authorize or trigger blind replay of external
   operations.
6. After a successful provider response, recheck challenge binding, expiry,
   policy version and **current** user/session/account/resource state. For an
   actual sensitive write, consume the challenge and perform the authorized
   mutation with the relevant session/version/state fences in one transaction.
   Bind any normal idempotency key to the authenticated principal and the exact
   action. A timed-out or uncertain commit is reconciled from trusted server
   state; never blindly execute the mutation again. No provider response by
   itself creates a durable privilege or permission to execute a different action.

If the operation cannot be atomically fenced with the challenge and the current
session, it remains disabled until an explicitly reviewed alternative exists.
Long-running/streaming work needs its own repeated session, consent and policy
checks and teardown; a single initial verdict cannot authorize an indefinite job.

## Failures, privacy and operations

Unknown/invalid evidence, stale or replayed challenge, project/package/release
mismatch, unavailable verifier, rate limit, timeout or malformed provider
response must not be treated as a positive verdict. For gated actions return a
generic, non-cacheable unavailable/denied result without exposing tokens or
provider internals. Distinguish temporary service outages from account problems
in operator metrics without revealing a detailed device fingerprint to clients.
Provide a separately designed accessible recovery/support path, with no insecure
fallback or discrimination against legitimate unsupported devices.

Keep provider credentials only on the server in an approved secret manager,
least-privilege project/service identity, short rotation and revocation procedures.
Keep tokens in memory for the minimum time; never log them or use as identifiers.
Record only minimal, coarse outcome categories and aggregate health/cost/abuse
metrics with access controls, bounded retention and explicit backup/deletion
policy; separately review linkability, location, vendor data handling, user
notice, legal basis, appeal and retention. No assertion of secure memory erasure
or provider network isolation is made. Monitor provider quota/exhaustion and
anomalies; circuit breakers and manual incident response must not convert an
outage into a bypass. Cost, provider terms, supported regions and devices,
key custody, SLAs and fallback are operator decisions, not repository defaults.

## Acceptance matrix before enabling

- Controlled provider/project fixtures: valid binding/release; wrong project,
  package, signing identity, release/version, action/resource, session/version,
  binding, issued time or policy version; absent/malformed verdict; unknown
  provider response; token too large; timeout, cancellation and provider outage.
- Replica-backed integration: concurrent challenge issuance and double claims;
  stale/revoked/banned sessions; challenge expiry at server time; duplicate and
  altered actions; concurrent logout/revocation, policy and release changes;
  unknown transaction commit and idempotent reconciliation; planned election,
  plus separately tested process crash, network partition and recovery outcomes.
- Client and staging: explicit consent/accessibility, cancellation and lifecycle;
  unsupported/offline devices, store versus non-store distributions, legitimate
  OEM false positives, provider quotas and delayed responses. Test physical
  devices and actual provider behavior in authorized staging, with no real user
  secrets. A local synthetic emulator or self-reported metadata is not evidence
  of an independently verified device.
- Independent security/privacy/accessibility reviews and provider/legal approval;
  documented operational ownership, alerting, rotation, recovery and rollback;
  production configuration and controlled staged rollout. Until all gates are
  satisfied, leave the feature disabled and retain the current fail-closed agent.
