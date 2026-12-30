# Active user session dependency (Phase 16)

**Experimental, not production-ready.** `require_active_session` is a FastAPI dependency for **user** routes. It is currently applied to `GET /auth/session`, which returns only `{ "active": true }` with `Cache-Control: no-store`, `POST /auth/logout`, which atomically clears the current session, the experimental `/integrity/challenge` and `/integrity/check` endpoints, the bounded `/tools/math` endpoint and the read-only `/auth/profile` endpoint. Signup, login, transfer, health and the foundation route have their existing public contracts. **This is not global middleware:** every future user-only route must explicitly depend on it. Phase 20 adds a separate owner-only router/guard; account recovery, quotas and other business permissions remain separate work. See [SESSION_CLEANUP_GUARDS.md](SESSION_CLEANUP_GUARDS.md). See [LOGOUT.md](LOGOUT.md).

## Behavior

- The dependency accepts exactly one `Authorization: Bearer <access-token>` header. It rejects missing, duplicate, malformed and oversized headers; it does not read tokens from query strings or cookies. It validates the signed token with the existing helper, including algorithm, issuer, audience, expiry, canonical email, user role, session ID and version. Owner tokens are rejected by this user-only dependency; owner authorization uses a separate guard. A token is checked again after the database read and activity touch in case it expired in flight; its verified expiry is retained in the internal principal so logout can check it again atomically.
- Every guarded request performs a new, bounded read and conditional majority-write activity touch of the matching user. Idle sessions expire after 30 minutes; pre-Phase-20 sessions missing activity metadata require reauthentication. The guard checks exact verified/ban status, canonical email, current session ID and version, and an aware, unexpired session expiry. MongoDB `$$NOW` and the application UTC clock both participate in expiry checks: synchronize clocks. It projects no password hash, mobile or name, and does not cache authorization across requests. The internal `ActiveSession` principal is sensitive and must never be logged, serialized to a response, or trusted beyond the current request.
- Missing, malformed, expired, invalid-signature, wrong-role or otherwise invalid tokens get 401 `INVALID_ACCESS_TOKEN`. A valid token whose user/session has been removed, banned, unverified, expired, replaced or version-changed gets 401 `SESSION_REVOKED`. Both include `WWW-Authenticate: Bearer`. An unavailable guard, missing index, unsupported read concern, database failure or timeout gets sanitized 503 `SESSION_CHECK_UNAVAILABLE`; there is no stale-cache or in-memory fallback. A malformed stored user ID also fails closed with 503.
- Signature verification **alone** still accepts an unexpired old token. The dependency rejects a transferred session's old token when it observes the new database state; mocked transfer tests cover that behavior. Real replica-set verification is pending. Do not put tokens, claims, user/session identifiers, database queries, credentials or request bodies into logs. Use HTTPS and audit proxy/server logs independently.

## Deployment and concurrency constraints

The guard uses a primary MongoDB **linearizable** read, the required `users_email_unique` index hint, server `maxTimeMS` of two seconds and application timeout of three seconds. Linearizable reads are deliberately fail-closed if the primary/majority or required index is unavailable and may be slower or costlier than other reads. This depends on the email lookup uniquely identifying a user and actually using that index; verify uniqueness, topology/sharding compatibility, and replica-set behavior in the target deployment. Session changes, bans and account-state updates must be majority-acknowledged for the intended ordering guarantees. The MongoDB documentation explains [linearizable read concern and its constraints](https://www.mongodb.com/docs/manual/reference/read-concern-linearizable/).

A request whose session was checked **before or concurrently with** a transfer/ban/logout can still be in flight afterward. This dependency is not a transaction lock. Sensitive mutations must also condition their database write on the still-current session/version and account state in the same atomic operation or an appropriately designed transaction. Long-lived streams/WebSockets require their own ongoing checks. Do not use a stale principal to authorize later background work. Do not interpret the user dependency as device integrity, official-build attestation, owner authorization, plan/quota enforcement, or proof of physical phone identity.

There is no unauthenticated IP-only guard on this endpoint yet; distributed traffic can cause JWT work and linearizable database reads. Add edge limits, observability without secrets, provider capacity controls and a trusted-proxy policy before deployment. The existing standalone Compose database cannot run the signup/transfer transactions; actual linearizable read support and failover behavior there or in a sharded deployment have not been verified.

## Using it in future routes

```python
from fastapi import Depends
from app.core.active_session import ActiveSession, require_active_session

@router.get("/example")
async def example(session: ActiveSession = Depends(require_active_session)):
    # Apply route-specific authorization and, for writes, atomic state predicates.
    return {"ok": True}
```

Use the authenticated principal rather than client-provided identity when applying per-user rate limits or querying records. Do not return the principal or its session ID. Independently review every new route and action.

## Verification

`PYTHONPATH=backend-api .venv/bin/pytest -q backend-api/tests/test_active_session.py` runs mocked header, state, failure, timeout, banned-user and post-transfer tests. `MONGO_REPLICA_TEST_URI` enables an isolated test that creates and drops a random database, performs a transfer and verifies the old/new tokens with the actual linearizable guard. The fake cannot reproduce MongoDB linearizability, primary failover, majority commit, query planning or race behavior. Live replica-set/failover tests, concurrent in-flight authorization tests, broader endpoint integration and real Brevo delivery remain pending.


### Driver wire-contract checks

Tests use the actual installed Motor driver against a scripted loopback MongoDB-wire server to inspect both user and owner session guard read/touch commands and map representative success, missing-record and error responses. The fake server does not evaluate MongoDB predicates or simulate linearizability, idle-time races, write durability or failover. A real isolated replica set and deployment remain necessary.
