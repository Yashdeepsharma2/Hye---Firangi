# Current API route abuse-review inventory

Source review only, not a security approval or production/edge test. The route
change-detector in `backend-api/tests/test_route_review_inventory.py` checks the
method/path/handler set in both application modes. It does **not** prove that a
limiter, authentication, body bound or response policy runs correctly. A change
inside an existing handler can bypass a guard without changing the inventory.
Functional tests, reviewer inspection and live edge assessment remain necessary.

The synthetic HTTP matrix in `backend-api/tests/test_route_rate_limit_matrix.py`
checks each currently inventoried route's bucket decision or explicit no-route-
bucket exception. With fake limiter decisions it verifies 429, limiter-unavailable
503, no-store, bucket names and ordering including the second transfer/owner OTP
checks. A route-set check makes a new method/path require deliberate matrix or
exception review. It overrides the user-session dependency and uses fake login
services, so it does not verify authentication, Mongo atomicity, real IP/proxy
configuration, production flood resistance or third-party abuse controls. It
also records examples where invalid input and missing authentication reject
before a route bucket is consulted; these paths still need edge protection. The
backend and disposable-replica jobs in [run #53130247907](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53130247907)
passed with this matrix; the replica job does not turn its fake limiter or
overridden session dependency into a live edge or production test.
Documentation endpoints are framework routes: enabled in development, disabled in
production. `/openapi.json`, `/docs` and `/redoc` need network restriction when
running development. Static/mounted apps, websockets and middleware-added behavior
are not assessed by this APIRoute-only test; adding those requires separate review.

| Method and path | Present source policy / limitation |
|---|---|
| GET `/`, `/health` | Public; no application rate limiter. Health reads database and reports maintenance. Production middleware separately gates `/` and exempts health. Edge protection is needed. |
| GET `/auth/profile` | User session, `profile` bucket after session validation. |
| POST `/auth/signup`, `/auth/signup/resend` | `otp_send` bucket; resend also has a server-time cooldown. Validation precedes route limiter. |
| POST `/auth/signup/verify` | `otp_verify` bucket. |
| POST `/auth/login` | `login` bucket. |
| POST `/auth/session/transfer/request` | `login` then `otp_send`; credential authentication precedes second limit. |
| POST `/auth/session/transfer/confirm` | `login` then `otp_verify`. |
| GET `/auth/session`, POST `/auth/logout` | User session guard; no route-level limiter. Logout is a recovery control, but still needs edge abuse assessment. |
| POST `/auth/password/reset/request`, `/auth/password/reset/confirm` | `otp_send`, `otp_verify` respectively; reset request also has cooldown. |
| POST `/auth/owner/login` | `owner_login` and, when 2FA is enabled, `otp_send`. |
| POST `/auth/owner/login/confirm` | `owner_login` then `otp_verify`. |
| GET `/owner/session`, POST `/owner/logout` | Owner session guard; no route-level limiter. |
| POST `/integrity/challenge`, `/integrity/check` | User session, distinct `integrity_challenge` / `integrity_check` buckets; self-reported integrity is not attestation. |
| POST `/agent/chat`, `/agent/step` | User session then `agent` bucket; both always return unavailable, no model execution. |
| POST `/tools/math` | User session then `math` bucket; separate body parser limits. |
| GET `/plans` | User session then `catalog` bucket; catalog is default disabled, no purchase. |

For every row, invalid authentication, validation or earlier work can happen
before the stated rate guard; do not assume it covers malformed or unauthenticated
traffic. Default container disables proxy-header trust, so clients behind a proxy
share the peer IP bucket. Actual edge identity, proxy bypass, flood capacity,
observability and service/recovery availability must be evaluated in the chosen
deployment. See `RATE_LIMITING.md` and `REQUEST_BOUNDS.md`. When adding a route,
review method/path, request and response limits, authentication ordering, early IP
protection, expensive work, outage semantics and privacy, then update both the
inventory and behavioral tests. Never treat changing the static list as proof of
protection.
