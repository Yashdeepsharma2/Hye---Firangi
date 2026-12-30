"""MongoDB lifecycle and indexes for the Firangi API.

Motor reconnects after temporary outages. Startup retries are bounded; only
transient connection errors are retried. Requests must handle database errors
rather than assuming a write that timed out was not applied.
"""

import asyncio
from typing import Any, Callable

from fastapi import Request
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING
from pymongo.errors import ConnectionFailure, PyMongoError

from app.core.email import canonical_email

# Each index is named to make production inspection and migrations explicit.
# Equality/filter indexes are separate where a compound index alone would not
# support a lookup on the second field.
INDEXES = {
    "users": [
        ([("email", ASCENDING)], {"name": "users_email_unique", "unique": True}),
        ([("unverified_expires_at", ASCENDING)], {"name": "users_unverified_ttl", "expireAfterSeconds": 0,
                                                  "partialFilterExpression": {"email_verified": False}}),
    ],
    "owner_config": [([("email", ASCENDING)], {"name": "owners_email_unique", "unique": True})],
    "plans": [([("plan_id", ASCENDING)], {"name": "plans_id_unique", "unique": True})],
    "plan_orders": [
        ([("order_id", ASCENDING)], {"name": "orders_id_unique", "unique": True}),
        ([("user_email", ASCENDING)], {"name": "orders_user_email"}),
        ([("status", ASCENDING)], {"name": "orders_status"}),
        ([("purchased_at", ASCENDING)], {"name": "orders_purchased_at"}),
    ],
    "activation_codes": [
        ([("code_hash", ASCENDING)], {"name": "codes_hash_unique", "unique": True}),
        ([("status", ASCENDING)], {"name": "codes_status"}),
    ],
    "email_otps": [
        ([("email", ASCENDING), ("purpose", ASCENDING)], {"name": "otps_email_purpose"}),
        ([("expires_at", ASCENDING)], {"name": "otps_expires_ttl", "expireAfterSeconds": 0}),
    ],
    "usage_logs": [
        ([("user_email", ASCENDING), ("created_at", ASCENDING)], {"name": "usage_user_created"}),
    ],
    "agent_usage": [
        ([("user_id", ASCENDING), ("created_at", ASCENDING)], {"name": "agent_usage_user_created"}),
        ([("expires_at", ASCENDING)], {"name": "agent_usage_expires_ttl", "expireAfterSeconds": 0}),
    ],
    "tamper_events": [
        ([("created_at", ASCENDING)], {"name": "tamper_created"}),
        ([("user_email", ASCENDING)], {"name": "tamper_user_email"}),
        ([("subject_digest", ASCENDING), ("created_at", ASCENDING)], {"name": "tamper_subject_created"}),
        ([("expires_at", ASCENDING)], {"name": "tamper_expires_ttl", "expireAfterSeconds": 0}),
    ],
    "app_releases": [([("version_code", ASCENDING)], {"name": "releases_version_unique", "unique": True})],
    "security_nonces": [([("expires_at", ASCENDING)], {"name": "nonces_expires_ttl", "expireAfterSeconds": 0})],
    "integrity_nonces": [([("expires_at", ASCENDING)], {"name": "integrity_nonces_expires_ttl", "expireAfterSeconds": 0})],
    "rate_limit_windows": [([("expires_at", ASCENDING)], {"name": "rate_limits_expires_ttl", "expireAfterSeconds": 0})],
}


def normalize_email(email: str) -> str:
    """Validate and canonicalize email consistently for writes and lookups."""
    return canonical_email(email)


async def create_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create the required indexes idempotently; conflicts fail startup."""
    for collection, indexes in INDEXES.items():
        for keys, options in indexes:
            await db[collection].create_index(keys, **options)


class MongoStartupError(RuntimeError):
    """Safe startup error without connection-string credentials or document data."""


class MongoDatabase:
    def __init__(
        self,
        uri: str,
        *,
        attempts: int = 3,
        retry_delay_seconds: float = 1.0,
        timeout_ms: int = 3000,
        client_factory: Callable[..., Any] = AsyncIOMotorClient,
    ) -> None:
        if attempts < 1 or retry_delay_seconds < 0 or timeout_ms < 1:
            raise ValueError("invalid MongoDB retry configuration")
        self._uri = uri
        self._attempts = attempts
        self._retry_delay_seconds = retry_delay_seconds
        self._timeout_ms = timeout_ms
        self._client_factory = client_factory
        self._client: Any = None
        self.db: Any = None

    async def connect(self) -> None:
        if self._client is not None:
            raise RuntimeError("MongoDB client is already connected")
        try:
            self._client = self._client_factory(
                self._uri,
                serverSelectionTimeoutMS=self._timeout_ms,
                connectTimeoutMS=self._timeout_ms,
                # Decode BSON dates as aware UTC datetimes for record validation.
                tz_aware=True,
                # Index creation can take longer than selecting a server.
                socketTimeoutMS=max(self._timeout_ms, 30000),
            )
            # URI database name is respected; a URI without one uses firangi.
            db = self._client.get_default_database(default="firangi")
            for attempt in range(self._attempts):
                try:
                    await self._client.admin.command("ping")
                    await create_indexes(db)
                    self.db = db
                    return
                except ConnectionFailure:
                    if attempt + 1 == self._attempts:
                        raise MongoStartupError(
                            "MongoDB unavailable after startup retries; check connectivity and configuration."
                        ) from None
                    await asyncio.sleep(self._retry_delay_seconds * (2 ** attempt))
        except MongoStartupError:
            self.close()
            raise
        except PyMongoError:
            self.close()
            raise MongoStartupError(
                "MongoDB setup failed; check credentials, URI, permissions, and existing indexes."
            ) from None
        except BaseException:
            # Includes cancellation, so a half-open client is never left behind.
            self.close()
            raise

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
        self._client = None
        self.db = None


def get_database(request: Request) -> AsyncIOMotorDatabase:
    """Dependency for future routes; only available after successful startup."""
    mongo = getattr(request.app.state, "mongo", None)
    if mongo is None or mongo.db is None:
        raise RuntimeError("MongoDB has not been initialized")
    return mongo.db
