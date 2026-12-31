"""Phase 04 security primitive tests; no real credentials or services required."""

import asyncio
import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.security import (
    InvalidAccessToken, consume_nonce, create_access_token, generate_otp,
    hash_password, hash_verification_value, issue_nonce, new_session_id,
    password_needs_rehash, verify_access_token, verify_password,
    verify_verification_value,
)

SECRET = "test-only-secret-with-at-least-32-characters"


def run(coro):
    return asyncio.run(coro)


def token(**overrides):
    values = {"email": "Test@Example.com", "role": "user", "session_id": new_session_id(),
              "session_version": 1, "secret": SECRET}
    values.update(overrides)
    return create_access_token(**values)


def test_argon2id_password_hashing_and_verification():
    first, second = hash_password("correct horse"), hash_password("correct horse")
    assert first.startswith("$argon2id$") and first != second
    assert verify_password("correct horse", first)
    assert not verify_password("wrong", first)
    assert not verify_password("x", "invalid-hash")
    assert not verify_password("x" * 1025, first)
    assert not password_needs_rehash(first)
    assert password_needs_rehash("invalid-hash")
    with pytest.raises(ValueError):
        hash_password("")


def test_otp_and_keyed_comparison():
    otp = generate_otp()
    assert len(otp) == 6 and otp.isascii() and otp.isdigit()
    args = {"secret": SECRET, "purpose": "signup", "subject": "test@example.com"}
    digest = hash_verification_value("012345", **args)
    assert digest != "012345"
    assert verify_verification_value("012345", digest, **args)
    assert not verify_verification_value("012346", digest, **args)
    assert not verify_verification_value("012345", digest, **{**args, "purpose": "reset"})
    assert not verify_verification_value("012345", digest, **{**args, "subject": "other@example.com"})
    assert not verify_verification_value("012345", "invalid", **args)
    assert not verify_verification_value("012345", digest, **{**args, "secret": "short"})
    with pytest.raises(ValueError):
        hash_verification_value("012345", **{**args, "secret": "short"})


def test_token_roundtrip_and_session_id():
    session = new_session_id()
    assert uuid.UUID(session).version == 4
    assert session != new_session_id()
    claims = verify_access_token(token(session_id=session), secret=SECRET)
    assert claims["email"] == "test@example.com"
    assert claims["role"] == "user"
    assert claims["session_id"] == session
    assert claims["session_version"] == 1
    assert claims["exp"] > claims["iat"]


def test_token_rejects_tampering_wrong_secret_and_malformed():
    encoded = token()
    header, payload, signature = encoded.split(".")
    tampered = f"{header}.{payload}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"
    for invalid, secret in ((tampered, SECRET), (encoded, "different-secret-at-least-32-characters"),
                            ("not-a-token", SECRET)):
        with pytest.raises(InvalidAccessToken):
            verify_access_token(invalid, secret=secret)
    with pytest.raises(ValueError):
        verify_access_token(encoded, secret="short")


@pytest.mark.parametrize("field,value", [
    ("exp", 1), ("role", "admin"), ("session_id", str(uuid.uuid1())),
    ("session_version", 0), ("session_version", True), ("email", "UPPER@EXAMPLE.COM"),
    ("aud", "wrong"), ("iss", "wrong"), ("token_type", "refresh"),
])
def test_signed_token_invalid_claims_rejected(field, value):
    claims = jwt.decode(token(), options={"verify_signature": False})
    claims[field] = value
    signed = jwt.encode(claims, SECRET, algorithm="HS256")
    with pytest.raises(InvalidAccessToken):
        verify_access_token(signed, secret=SECRET)


def test_token_rejects_missing_claim_wrong_algorithm_and_oversized_lifetime():
    claims = jwt.decode(token(), options={"verify_signature": False})
    with pytest.raises(InvalidAccessToken):
        verify_access_token(jwt.encode(claims, SECRET, algorithm="HS384"), secret=SECRET)
    too_long = {**claims, "exp": claims["iat"] + 86401}
    with pytest.raises(InvalidAccessToken):
        verify_access_token(jwt.encode(too_long, SECRET, algorithm="HS256"), secret=SECRET)
    del claims["session_id"]
    with pytest.raises(InvalidAccessToken):
        verify_access_token(jwt.encode(claims, SECRET, algorithm="HS256"), secret=SECRET)
    with pytest.raises(ValueError):
        token(ttl_seconds=86401)
    with pytest.raises(ValueError):
        token(session_id="invalid")


class NonceCollection:
    def __init__(self):
        self.docs = {}
        self.options = []

    def with_options(self, **kwargs):
        self.options.append(kwargs)
        return self

    async def insert_one(self, doc):
        self.docs[doc["_id"]] = doc
        return type("Result", (), {"acknowledged": True})()

    async def find_one_and_delete(self, query):
        doc = self.docs.get(query["_id"])
        if doc is not None and doc["expires_at"] > query["expires_at"]["$gt"]:
            return self.docs.pop(query["_id"])
        return None


class FakeDatabase:
    def __init__(self):
        self.nonces = NonceCollection()

    def __getitem__(self, name):
        assert name == "security_nonces"
        return self.nonces


def test_nonce_is_hashed_and_single_use():
    async def exercise():
        db = FakeDatabase()
        nonce = await issue_nonce(db)
        digest = hashlib.sha256(nonce.encode("ascii")).hexdigest()
        assert digest in db.nonces.docs and nonce not in str(db.nonces.docs)
        assert await consume_nonce(db, nonce)
        assert not await consume_nonce(db, nonce)
        assert not await consume_nonce(db, "invalid")
        assert len(db.nonces.options) == 3
        assert all(option["write_concern"].document == {"w": "majority"} for option in db.nonces.options)
    run(exercise())


def test_nonce_expiry_checked_even_before_ttl_cleanup():
    async def exercise():
        db = FakeDatabase()
        nonce = await issue_nonce(db)
        digest = hashlib.sha256(nonce.encode("ascii")).hexdigest()
        db.nonces.docs[digest]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        assert not await consume_nonce(db, nonce)
        assert digest in db.nonces.docs
    run(exercise())


def test_concurrent_nonce_consumption_has_one_winner():
    async def exercise():
        db = FakeDatabase()
        nonce = await issue_nonce(db)
        results = await asyncio.gather(*(consume_nonce(db, nonce) for _ in range(30)))
        assert sum(results) == 1
    run(exercise())


def test_invalid_nonce_ttl():
    with pytest.raises(ValueError):
        run(issue_nonce(FakeDatabase(), ttl_seconds=301))
