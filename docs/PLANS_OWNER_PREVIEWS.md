> The separately opt-in read-only authenticated `/plans` endpoint is documented in [PLAN_CATALOG.md](PLAN_CATALOG.md). Signed-in user screens offer an explicit tap to load the server catalog separately from the static examples. Checkout and entitlement remain disabled; the endpoint is disabled by default.

# Plan and owner previews (phases 86–90)

These phases are **partial**, not a production billing or owner-admin system. Existing initial ₹20/₹40/₹60 seed plans are inactive. No real purchases, payment processing, activation, expiry enforcement, ledger or administrative controls are enabled. `/agent/chat` and `/agent/step` remain fail-closed; quota and license services remain placeholders. Do not use the project for real money or secrets.

## Plan examples (86)

`PlanPreviewScreen` includes static examples reachable from sign-in and the signed-in home screen. The optional server catalog is available only to a signed-in user and requires an explicit tap. It shows Starter, Pro and Ultra as **planning examples, not offers**, with sample prices, monthly task counts and steps per task matching the current seed's planning defaults. These constants are not downloaded from the server and may diverge; neither these samples nor the seed prove a subscription exists or provide actual quota enforcement. The static examples display no account, expiry or purchase history; the explicitly requested server catalog is a separate read-only section. It has no checkout, UPI/QR, UTR, activation-code input, intent or network request, and warns users not to pay or enter a code.

The sample data has a pure Kotlin host check; source checks inspect the screen for stated limitations. English/Hindi source strings and heading semantics have been added to the static preview, but those changes and their source checks have not been built or run. Translation accuracy and screen-reader behavior remain unverified. Compose rendering, navigation, accessibility, screen sizes/localization and integration have **not** been tested with an Android SDK, emulator or device. A real plans screen requires an authenticated server-sourced catalog and entitlement, loading/error/expiry states, validated purchase and redemption workflows, transparent terms and end-to-end testing. Never treat static client prices or limits as authoritative.

## Expiry (87)

`expiry_preview.compare_expiry` compares two caller-supplied UTC-aware timestamps with a 1–30-day caller-supplied reminder window: expiration is inclusive, a future time within the window reports reminder window, a later time reports active, and invalid/missing/naive or non-UTC dates report unknown. No database, trusted clock, plan state or user identity is checked. These labels are **not entitlement decisions** and the helper is not called by any endpoint, scheduler or user interface. It sends no reminder, performs no rollover, modifies nothing and does not enforce expiry. The existing `expiry_scheduler.py` remains a placeholder.

Future real enforcement needs database-authoritative time and entitlement state, explicit renewal/extension and boundary policy, idempotent work, transactional updates, fresh session checks, retriable delivery with a durable outbox and reminder deduplication. Expired plans must fail closed independently of background scheduling. Test boundaries, concurrent renewal, multiple workers, downtime, retries, delivery ambiguity and replica-set failover. An email queue acceptance is not proof of inbox delivery.

## Owner login and controls (88, 90)

The app already had an experimental owner sign-in path and a server-validated `/owner/session` check. A new Settings entry on the signed-out screen leads to that same sign-in flow; signed-in users must sign out before switching accounts. A signed-in owner's home screen explicitly says controls, purchase ledger and approvals are unavailable. The Settings link is navigation only: it does not create an owner, grant permissions or bypass server checks. Existing owner auth/session handling, optional email 2FA and logout limitations still apply; real MongoDB replica-set, Brevo and Android-device validation remain pending. See `OWNER_LOGIN.md` and `SESSION_CLEANUP_GUARDS.md`.

The registered `/owner` routes are guarded `GET /owner/session` and `POST /owner/logout`. No admin mutations, session list, bans, gifts, plan changes, prices, quotas, keys, models, tamper logs, announcements, maintenance controls, CSV export or live web panel were added. Future controls must use fresh server-side owner authorization for each operation, least privilege, scoped validation, step-up confirmation for sensitive changes, concurrency control, audit records without secrets and recovery procedures. Do not send provider keys to a browser or Android client. Source-level checks cannot prove authorization or privacy of a future endpoint.

## Synthetic ledger arithmetic (89)

`ledger_preview` accepts at most 1,000 immutable synthetic status/amount rows, denominated in integer paise, and offers status filtering and simple aggregate counts. It has no buyer, email, UTR, order ID, dates, code, storage or endpoint. The sum labelled `approved_amount_paise` merely adds caller-supplied approved and redeemed example rows: **approval is not evidence of payment**. The optional difference subtracts a caller-supplied cost; unknown cost remains `None`. Neither number represents verified revenue, actual AI expense, net income, refunds, tax, fees or profit. No real ledger data should be passed to this disconnected primitive.

A future ledger requires fresh owner authorization, verified/reconciled payment events and deduplicated UTR handling, safe pagination and filters, coherent snapshots, refunds/chargebacks, privacy-aware display/export, accurately attributed provider costs, explicit accounting definitions and tests for concurrent state changes. An approval queue cannot safely be enabled before the transactional order/activation workflow and durable email reconciliation described in `BILLING_PREVIEWS.md` exist.

## Verification limits

Python tests use synthetic dates/statuses and check that no additional `/owner` routes were registered. Kotlin host tests inspect static sample data, while Python source checks assert warning text and absence of transaction input on that screen. These are not a Compose build, emulator, MongoDB transaction/failover test, payment verification or Brevo integration. Live provider, real account, notification and administrative behavior remain unverified.
