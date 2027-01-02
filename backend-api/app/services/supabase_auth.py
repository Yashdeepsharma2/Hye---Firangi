"""Supabase Auth client for a future migration, deliberately not wired to routes.

This client does not issue Firangi sessions, grant owner access, store profile
information, or replace the existing database. The caller must verify user
identity with the provider before using a token for any protected operation.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from uuid import UUID

import httpx


class SupabaseAuthUnavailable(Exception):
    """The provider could not safely complete the request; outcome may be unknown."""


class SupabaseInvalidCredentials(Exception):
    """Credentials or verification code were rejected."""


class SupabaseRateLimited(Exception):
    """The provider refused requests due to rate limiting."""


@dataclass(frozen=True)
class SupabaseSession:
    # Do not put credentials in dataclass repr or logs. The caller must not treat
    # an unverified local JWT payload as authorization.
    access_token: str = field(repr=False)
    user_id: str = field(repr=False)
    expires_in: int


class SupabaseAuth:
    """Bounded, non-retrying user-auth requests to one explicit Supabase project.

    Accepts only publishable keys, not service-role credentials. HTTP errors are
    mapped to fixed exceptions; remote response text is never returned or logged.
    This is an isolated migration component, not a running authentication route.
    """

    def __init__(self, project_url: str, publishable_key: str, *,
                 transport: httpx.AsyncBaseTransport | None = None) -> None:
        try:
            parsed = urlsplit(project_url)
            host = parsed.hostname or ""
            if (parsed.scheme != "https" or not re.fullmatch(r"[a-z0-9]{1,63}\.supabase\.co", host)
                    or parsed.netloc != host or parsed.path not in ("", "/") or parsed.query or parsed.fragment
                    or not publishable_key.startswith("sb_publishable_")
                    or not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]{10,200}", publishable_key)):
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError("Invalid Supabase public project configuration") from None
        self._key = publishable_key
        self._client = httpx.AsyncClient(base_url=f"https://{host}/auth/v1/", transport=transport,
                                         follow_redirects=False, timeout=httpx.Timeout(15.0), trust_env=False)

    @classmethod
    def from_public_config(cls, path: str | Path, *,
                           transport: httpx.AsyncBaseTransport | None = None) -> "SupabaseAuth":
        """Load explicitly chosen public project settings; never read a password or secret key.

        Configuration is opt-in: loading it does not send a request or enable
        any routes. Project URL/key are public, but must be independently verified.
        """
        try:
            with Path(path).open("rb") as handle:
                raw = handle.read(8193)
            if len(raw) > 8192:
                raise ValueError
            config = json.loads(raw)
            if not isinstance(config, dict) or set(config) != {"project_url", "publishable_key"}:
                raise ValueError
            if not all(isinstance(config[key], str) for key in config):
                raise ValueError
            return cls(config["project_url"], config["publishable_key"], transport=transport)
        except (OSError, ValueError, TypeError, UnicodeError):
            raise ValueError("Invalid Supabase public project configuration") from None

    async def close(self) -> None:
        await self._client.aclose()

    @staticmethod
    def _input(email: str, password: str | None = None, otp: str | None = None) -> None:
        if (not isinstance(email, str) or not 3 <= len(email) <= 254 or email != email.strip()
                or any(ord(c) < 33 or ord(c) == 127 for c in email) or email.count("@") != 1):
            raise ValueError("Invalid authentication input")
        if password is not None:
            if not isinstance(password, str):
                raise ValueError("Invalid authentication input")
            try:
                size = len(password.encode("utf-8"))
            except UnicodeEncodeError:
                raise ValueError("Invalid authentication input") from None
            if len(password) < 12 or size > 1024:
                raise ValueError("Invalid authentication input")
        if otp is not None and (not isinstance(otp, str) or not re.fullmatch(r"[0-9]{6,8}", otp)):
            raise ValueError("Invalid authentication input")

    async def _request(self, method: str, path: str, body: dict | None = None, *,
                       params: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        headers = {"apikey": self._key, "Cache-Control": "no-store"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        try:
            async with self._client.stream(method, path, params=params, json=body, headers=headers) as response:
                raw = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(raw) + len(chunk) > 65536:
                        raise SupabaseAuthUnavailable()
                    raw.extend(chunk)
                if response.status_code == 429:
                    raise SupabaseRateLimited()
                if not 200 <= response.status_code < 300:
                    return response.status_code, {}
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise SupabaseAuthUnavailable()
                return response.status_code, result
        except (SupabaseAuthUnavailable, SupabaseRateLimited):
            raise
        except (httpx.HTTPError, ValueError, UnicodeError, TypeError):
            raise SupabaseAuthUnavailable() from None

    @staticmethod
    def _session(result: dict) -> SupabaseSession:
        token = result.get("access_token")
        expires = result.get("expires_in")
        user = result.get("user")
        user_id = user.get("id") if isinstance(user, dict) else None
        if (not isinstance(token, str) or not 1 <= len(token) <= 8192
                or any(ord(ch) < 33 or ord(ch) > 126 for ch in token)
                or result.get("token_type") != "bearer" or type(expires) is not int or not 1 <= expires <= 86400
                or not isinstance(user_id, str)):
            raise SupabaseAuthUnavailable()
        try:
            parsed = UUID(user_id)
            if str(parsed) != user_id:
                raise ValueError
        except (ValueError, AttributeError):
            raise SupabaseAuthUnavailable() from None
        return SupabaseSession(access_token=token, user_id=user_id, expires_in=expires)

    async def sign_up(self, email: str, password: str) -> None:
        """Request email verification; neither creates a Firangi session nor confirms delivery."""
        self._input(email, password)
        status, response = await self._request("POST", "signup", {"email": email, "password": password})
        if status not in (200, 201) or response.get("access_token") is not None or response.get("session") is not None:
            # A returned session can indicate email confirmation is disabled. The
            # provider may nevertheless have created an account; do not retry blindly.
            raise SupabaseAuthUnavailable()
        user = response.get("user", response)
        try:
            user_id = user.get("id") if isinstance(user, dict) else None
            if not isinstance(user_id, str) or str(UUID(user_id)) != user_id:
                raise ValueError
        except (ValueError, AttributeError):
            raise SupabaseAuthUnavailable() from None

    async def sign_in(self, email: str, password: str) -> SupabaseSession:
        self._input(email, password)
        status, response = await self._request("POST", "token", {"email": email, "password": password},
                                            params={"grant_type": "password"})
        if status in (400, 401, 403, 422):
            raise SupabaseInvalidCredentials()
        if status != 200:
            raise SupabaseAuthUnavailable()
        return self._session(response)

    async def verify_signup(self, email: str, otp: str) -> SupabaseSession:
        """Verify the provider's emailed signup code; do not infer delivery or issuer."""
        self._input(email, otp=otp)
        status, response = await self._request("POST", "verify", {"type": "signup", "email": email, "token": otp})
        if status in (400, 401, 403, 422):
            raise SupabaseInvalidCredentials()
        if status != 200:
            raise SupabaseAuthUnavailable()
        return self._session(response)

    async def verified_user_id(self, token: str) -> str:
        """Ask Supabase to validate a token; no local JWT parsing or owner inference."""
        if (not isinstance(token, str) or not 1 <= len(token) <= 8192
                or any(ord(ch) < 33 or ord(ch) > 126 for ch in token)):
            raise SupabaseInvalidCredentials()
        status, result = await self._request("GET", "user", token=token)
        if status in (400, 401, 403):
            raise SupabaseInvalidCredentials()
        if status != 200:
            raise SupabaseAuthUnavailable()
        user_id = result.get("id")
        try:
            if not isinstance(user_id, str) or str(UUID(user_id)) != user_id:
                raise ValueError
        except (ValueError, AttributeError):
            raise SupabaseAuthUnavailable() from None
        return user_id
