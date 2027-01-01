# Signing-secret rotation — synthetic rehearsal and open risks

**Not an approved or production-tested procedure.** The application uses one
configured server-side `APP_SIGNING_SECRET` per process; it has no key-version
field, coordinated multi-key acceptance or rotation controller. Do not change a
real secret based only on these tests. A deployment owner and independent security
reviewer must approve a platform-specific incident, cutover and recovery plan.
Never put real secrets, token values, OTPs, recipient details, database URIs or
credential-bearing diagnostic logs into chat, Git, shell history or CI.

## Current functional behavior

- User and owner access tokens issued under the prior secret fail validation on
  a process configured with a different secret. Outstanding OTP digests created
  with the prior secret no longer match verification under the new secret.
  Delivery may be delayed; a later message is not proof that its code is current.
  Rotation is not a replacement for account/session recovery or mailbox security.
- The user session record remains active in MongoDB after changing only the
  secret. A valid password login can still return the existing-session conflict
  until the normal expiry/idle policy or a separately supported recovery path
  applies. The client cannot use its old token to log out against a new-key
  process. Verify the actual user experience and availability of recovery mail
  before any cutover. Do not bulk-edit session documents or bypass security
  controls as an ad hoc workaround. Already admitted requests can finish.
- Different signing secrets create separate keyed application rate-limit
  buckets. During mixed-version operation, per-IP and per-email limits can split;
  a switch also starts a new set of buckets. The shared SMTP-attempt budget uses
  separate fixed database windows and is not reset merely by changing this key,
  provided the same guarded database and mail configuration are still used.
  Neither budget covers traffic outside that database. Independently designed
  edge/provider protections and coordinated operations are needed.
- Processes retain their configured secret until restarted/reconfigured. Rolling
  out some old-key and some new-key instances can produce inconsistent auth,
  verification and rate-limit behavior. A maintenance flag does not itself stop
  already-running requests or other workers. There is no proof of an atomic
  multi-process cutover, and restoring an old secret or database snapshot may
  have serious session and incident consequences; never assume rollback is safe.

## Before a real change

Identify an authorized operator and separate approver, deployment/secret-store
owners and incident contacts. Independently verify the target environment without
exposing its configuration, establish protected secret custody, prepare a tested
recovery/communications plan, check supported session and mailbox recovery, and
review availability, rate limiting, backup/restore, in-flight work and mixed
versions. Plan whether to suspend sensitive traffic and workers; define a
platform-specific method to prove every instance has switched without printing
secret material. Avoid treating a timeout or unknown provider/database outcome as
proof of failure. Escalate rather than improvising when state is uncertain or
recovery is not available. Secret rotation for SMTP, provider keys, TLS, database
credentials and owner passwords is separate and may have different revocation,
overlap and outage semantics.

## Test evidence and limits

Synthetic tests in `backend-api/tests/test_secret_rotation_rehearsal.py` cover
old/new token and pending-code behavior, fake rate-limit window separation and
fixed shared-mail budget behavior. The opt-in disposable-replica test exercises
actual user and owner guards, login conflict while an old session remains and a
new login after an artificially expired synthetic session. It does not configure
or rotate a real secret, test a real mailbox, implement a rotation tool, examine
production data, validate a recovery procedure, or model multi-node partitions,
in-flight requests, full mixed-worker rollout or an incident. The artificial
session change is test-only, not an operational instruction. See `panding.md` for
hosted test status; task 23 remains open pending a real approved procedure and
rehearsal. Owner credential changes are a separate subject in
`OWNER_CREDENTIAL_CHANGE_DESIGN.md`.

Hosted push run [#53109779119](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53109779119) passed the disposable-replica rehearsal and backend suite. No actual secret or production environment was changed.
