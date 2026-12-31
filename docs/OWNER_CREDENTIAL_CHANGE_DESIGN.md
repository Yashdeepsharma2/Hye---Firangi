# Owner credential change: proposed safety requirements

**Design and synthetic tests only. Not an approved or executable production runbook.** There is no owner password/2FA management endpoint or supported administrative rotation tool. Do not edit the owner database manually using the test code. A production procedure requires a reviewed tool, named operators, secure credential custody, a safe recovery method, deployment rehearsal and independent security approval. Re-running the seed is insert-only and does not rotate an existing owner.

## Preconditions and custody

1. Declare an incident/change owner and a separate approver; verify the exact target database and cluster, access control, encrypted transport and application revision independently. Ensure clocks are synchronized and every active instance uses compatible authorization code. The seed's database-name confirmation alone does not identify a cluster.
2. Establish a tested, restricted backup and restoration plan, audit and maintenance window. Ensure access to the owner mailbox and a separately approved recovery method. Email OTP is not phishing-resistant; turning it off lowers assurance and must never be an automatic fallback to delivery failure. If stronger alternate protection and explicit approval are unavailable, stop rather than disabling it.
3. Generate a new unique credential through approved secret-handling infrastructure. Never include passwords, OTPs, token values, database URIs or hashes in tickets, shell history, logs, command arguments or chat. Prevent accidental copying and control backup/access retention. Revoke compromised credentials and notify the incident owner without revealing them.

## Required single-record transition

A future reviewed administrative tool must read and validate the singleton owner and all exact scalar types, including both counters and `is_owner`. It must prevent overflow, reject legacy/malformed or ambiguous state unless a reviewed migration resolves it, and use compare-and-set against the exact identity, current password hash, 2FA setting, session version and OTP generation it authenticated. Compute the new password hash using the current approved backend implementation; do not use a client hash as authentication. Never print the snapshot or its hash. A single majority-acknowledged atomic update must:

- Set the intended new credential and/or explicitly approved 2FA state; reject unrelated or stale changes.
- Increment **both** `session_version` and `owner_otp_generation` exactly once. Never reset or reuse counters, including after restore.
- Clear active session ID, session expiry and activity; decide cooldown handling explicitly. Pending OTPs must no longer match the new version/generation/credential binding. Do not depend on asynchronous TTL deletion.
- Fail closed on mismatch, invalid state, lack of majority or unavailable authorization. The state may have changed between reading and writing; a timeout, cancellation or lost response may have committed. Do **not** repeat blindly: stop, investigate using an independently approved reconciliation workflow and current state, and record only sanitized outcomes.

For password-only changes, preserve the intended 2FA setting. For 2FA changes, preserve the password unless a separately approved combined change is intended. Changing mailbox identity is a separate recovery problem; verify control through an independent channel before any transition. A rollback must be a new approved change with fresh generations, not a database snapshot restoration that resurrects sessions or OTPs. Coordinate mixed versions and suspend sensitive operations if revocation cannot be trusted. Previously authorized in-flight requests can still finish; this transition is not a cancellation barrier.

## Verification and failure handling

On an isolated staging replica and synthetic account, test old password rejection after password change, old session rejection, pending OTP rejection, stale snapshots, correct new sign-in and policy/2FA path, repeated operations, concurrent login and credential changes, unknown writes, majority loss, failover, malformed/legacy records and restore behavior. Check mailbox delivery with a controlled inbox without logging codes. Verify recovery access before ending maintenance; if verification is inconclusive, keep privileged operations disabled and escalate. Do not report success because an API request timed out or because a seed command returned success. Require an independent reviewer to sign off on the actual tool, environment and incident procedures before production use.

Hosted run 52932670666 passed narrow synthetic single-node tests of atomic owner-state changes and old-session/OTP fences. Those tests do not implement this procedure, prove every race, model a network partition, verify actual mail, deliver an operator tool or grant approval for direct production changes. See `OWNER_LOGIN.md` and `SESSION_CLEANUP_GUARDS.md` for current limitations.
