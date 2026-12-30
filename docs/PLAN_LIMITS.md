# Firangi — Phase 07 seeded plan defaults

These are **initial planning defaults**, not working subscriptions. The seed inserts missing records only and does not overwrite existing prices, limits, visibility, or activation status. All four new records are seeded `is_active: false`: do not offer or sell them until billing, server-side authorization, accounting, quota enforcement, and launch checks exist. The public flag describes intended future visibility, not current availability.

| Plan | Price / month | Tasks / month | Flash-Lite input / month | Flash-Lite output + thinking / month | Pro input / output | Camera requests / month | PDF requests / month | Max steps / task |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Firangi Starter | ₹20 | 50 | 100,000 | 10,000 | 0 / 0 | 5 | 3 | 8 |
| Firangi Pro | ₹40 | 100 | 200,000 | 20,000 | 0 / 0 | 10 | 6 | 12 |
| Firangi Ultra | ₹60 | 150 | 300,000 | 30,000 | 0 / 0 | 15 | 9 | 16 |
| Firangi Owner | ₹0 | Unlimited | Unlimited | Unlimited | Unlimited | Unlimited | Unlimited | Unlimited |

The ₹40 plan name **Pro** does not include access to a Gemini Pro model: the paid-plan Pro token allowances are zero. Paid defaults target `gemini-3.5-flash-lite`; confirm model availability and the `active_gemini_model` setting before launch. Camera/PDF allowances are additional ceilings, not additional token budgets: their model use must also consume the relevant token limits. Output caps must include thinking tokens. The actual billing-period boundaries/reset, image/PDF token accounting, request limits, and atomic reservation/reconciliation remain to be implemented and verified.

The Owner plan is intentionally non-public and marked owner-only, with `null` limits to represent planned unlimited access. **Neither the `unlimited` flag nor a null cap is authorization.** Future server routes must authenticate the owner role before any bypass or assignment; paid users must never inherit owner access from request data or a missing cap. Owner unlimited model usage can still incur real provider costs and needs an independent operational spend safeguard.

## Example cost assumptions, not a guarantee

For illustration only, at **₹90/USD** and paid Standard `gemini-3.5-flash-lite` rates of **$0.30 per million input tokens** and **$2.50 per million output/thinking tokens**, the listed paid input and output ceilings correspond to ₹4.95, ₹9.90, and ₹14.85 respectively. These figures are not current price commitments, actual bills, or profit guarantees. Taxes, currency conversion, provider price changes, grounding, other models/modalities, retries, refunds, email, and hosting may add costs. Verify [Google's current pricing](https://ai.google.dev/gemini-api/docs/pricing) and provider terms before launch.

No token, task, step, camera, PDF, or budget cap is currently enforced. Before activating plans, implement server-side quota guards and concurrent-request-safe reservations, track all billable token categories, price changes and extras, define monthly periods, enforce owner-only access, and test failures and edge cases against a real database. The model router must explicitly map approved model IDs to their quota/cost category and fail closed for unknown or more expensive models; changing `active_gemini_model` must not bypass caps. Live seed and quota integration tests remain pending.
