# Launch rehearsal — blocked / not executed (phase 100)

**No launch or full rehearsal has been performed.** The current repository is an experimental prototype. Do not use real accounts, personal data, secrets or payments. A green synthetic test suite does not approve a launch. This checklist is a plan, not evidence that any step succeeded.

## Blocking prerequisites

- [ ] Independent legal, privacy, accessibility and security review; identify operator, support and incident contacts and publish accurate approved notices.
- [ ] Official Android SDK build and signed final APK; independently verify certificate, package, version, DEX and final artifact digest and controlled distribution/rollback. CI release workflow is still a scaffold.
- [ ] Device/OEM, security, resource, notification, accessibility, consent and lifecycle tests, including stop/revocation and supported versions.
- [ ] Isolated MongoDB replica-set integration/failover tests; secure hosting, real mail delivery, backup/restore drill, monitoring and cost/retention review.
- [ ] Safe, consent-bound assistant/wake and execution design, actual model integration, trustworthy authorization, atomic quotas and cost accounting. Agent endpoints currently return 503; wake model and real automation are absent.
- [ ] Verified order/payment reconciliation, authenticated owner approval, transactional single-use activation/redemption, expiry, ledger, refunds and support. UPI, paid plans and billing are not implemented; sample plan cards are not offers.

## Future isolated rehearsal sequence

Use an isolated staging environment, synthetic identities, a controlled test email inbox, dedicated test devices and a payment **sandbox only**; never send real funds or customer data. Stop at any missing capability, unexpected data exposure or unsafe behavior. Record failures without putting credentials, tokens, OTPs, screen contents or personal data in evidence.

| Step | Expected acceptance once implemented | Current status |
| --- | --- | --- |
| Install and update | Trusted final signed APK, integrity and rollback verified | Not run; OTA and signing process incomplete |
| Signup and OTP | Synthetic signup, delivered code, verification, failure/retry recovery | Not run on live replica set/Brevo |
| Session lock and transfer | Old session rejected, races and lost response handled | Not run end-to-end; recovery incomplete |
| Wake and assistant | Explicit consent, tested wake detection, safe observe/act/stop | Not run; wake/actions/agent unavailable |
| Plan/UPI order | Trusted plan, sandbox payment reconciliation and duplicate handling | Not run; no billing implementation |
| Owner approval | Fresh authorized owner, atomic decision and code creation | Not run; no owner operations |
| Code delivery/redemption | Verified buyer, durable delivery, single-use transaction and extension | Not run; workflow absent |
| Ledger and cost | Reconciled payment/refund and actual usage metrics | Not run; no real ledger or quota accounting |
| Support and recovery | Validated privacy requests, incident handling, backups and refunds | Not run; procedures not established |

## Evidence template

For every step, record: isolated environment and build/commit identifier, date and tester, prerequisites, sanitized steps, expected and actual result, evidence location/access, issue owner/severity, retest and residual risk. Mark each as pass/fail/blocked, never pass an untested step. Obtain explicit sign-off from security, privacy/legal, engineering, operations and product after blockers are closed. See `RELEASE_READINESS_AUDIT.md`, `PERFORMANCE_OEM_TEST_PLAN.md` and `DEPLOYMENT_READINESS.md`.
