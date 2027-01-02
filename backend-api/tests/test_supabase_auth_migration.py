"""Synthetic HTTP tests only; no external Supabase project is contacted."""
import asyncio
import json

import httpx
import pytest

from app.services.supabase_auth import (
    SupabaseAuth, SupabaseAuthUnavailable, SupabaseInvalidCredentials, SupabaseRateLimited,
)

PROJECT = "https://exampleproject.supabase.co"
KEY = "sb_publishable_abcdefghijklmnop"
EMAIL = "person@example.test"
PASSWORD = "correct-horse-battery"
USER_ID = "6be3b73b-9c7a-442f-b66c-5095bd6f9f24"


def run(coro):
    return asyncio.run(coro)


def session_data():
    return {"access_token": "synthetic.access.token", "refresh_token": "synthetic-refresh",
            "token_type": "bearer", "expires_in": 3600, "user": {"id": USER_ID}}


def test_signup_login_verify_contract_and_redacted_session():
    calls = []
    def respond(request):
        calls.append(request)
        if request.url.path.endswith("/signup"):
            return httpx.Response(200, json={"id": USER_ID})
        return httpx.Response(200, json=session_data())

    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(respond))
        try:
            assert await auth.sign_up(EMAIL, PASSWORD) is None
            logged_in = await auth.sign_in(EMAIL, PASSWORD)
            verified = await auth.verify_signup(EMAIL, "123456")
            assert logged_in.access_token == verified.access_token
            assert logged_in.user_id == USER_ID
            assert logged_in.expires_in == 3600
            assert USER_ID not in repr(logged_in)
            assert logged_in.access_token not in repr(logged_in)
            assert not hasattr(logged_in, "refresh_token")
        finally:
            await auth.close()
    run(scenario())
    assert [r.url.path for r in calls] == ["/auth/v1/signup", "/auth/v1/token", "/auth/v1/verify"]
    assert calls[1].url.params["grant_type"] == "password"
    assert all(r.headers["apikey"] == KEY for r in calls)
    assert json.loads(calls[2].content)["type"] == "signup"
    assert all("authorization" not in r.headers for r in calls)


@pytest.mark.parametrize("project", ["http://exampleproject.supabase.co", "https://evil.test",
    "https://exampleproject.supabase.co.evil.test", "https://user@exampleproject.supabase.co",
    "https://exampleproject.supabase.co:443", "https://exampleproject.supabase.co/a",
    "https://exampleproject.supabase.co?x=1", "https://exampleproject.supabase.co#x"])
def test_project_origin_is_strict(project):
    with pytest.raises(ValueError, match="configuration"):
        SupabaseAuth(project, KEY)


@pytest.mark.parametrize("key", ["", "service_role_key", "sb_secret_abcdefghijkl", "sb_publishable_short"])
def test_non_publishable_keys_are_not_accepted(key):
    with pytest.raises(ValueError, match="configuration"):
        SupabaseAuth(PROJECT, key)


@pytest.mark.parametrize("status,exception", [(400, SupabaseInvalidCredentials), (401, SupabaseInvalidCredentials),
    (403, SupabaseInvalidCredentials), (422, SupabaseInvalidCredentials), (429, SupabaseRateLimited),
    (500, SupabaseAuthUnavailable), (302, SupabaseAuthUnavailable)])
def test_remote_errors_are_bounded_and_never_echoed(status, exception):
    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(
            lambda _: httpx.Response(status, text="sensitive upstream error")))
        try:
            with pytest.raises(exception) as exc:
                await auth.sign_in(EMAIL, PASSWORD)
            assert "sensitive" not in str(exc.value)
            assert PASSWORD not in repr(exc.value)
        finally:
            await auth.close()
    run(scenario())


@pytest.mark.parametrize("result", [None, {}, {"access_token": "abc"},
    {**session_data(), "token_type": "not-bearer"}, {**session_data(), "expires_in": True},
    {**session_data(), "user": {"id": "not-a-uuid"}}, {**session_data(), "access_token": "x\ny"}])
def test_malformed_sessions_fail_closed(result):
    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(lambda _: httpx.Response(200, json=result)))
        try:
            with pytest.raises(SupabaseAuthUnavailable):
                await auth.sign_in(EMAIL, PASSWORD)
        finally:
            await auth.close()
    run(scenario())


@pytest.mark.parametrize("result", [{}, session_data(), {"id": USER_ID, "session": {"access_token": "x"}}])
def test_signup_rejects_missing_identity_or_unconfirmed_session_policy(result):
    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(lambda _: httpx.Response(200, json=result)))
        try:
            with pytest.raises(SupabaseAuthUnavailable):
                await auth.sign_up(EMAIL, PASSWORD)
        finally:
            await auth.close()
    run(scenario())


def test_response_size_and_transport_failures_fail_closed():
    async def scenario():
        for transport in (
            httpx.MockTransport(lambda _: httpx.Response(200, content=b"x" * 65537)),
            httpx.MockTransport(lambda request: (_ for _ in ()).throw(httpx.ConnectError("secret", request=request))),
        ):
            auth = SupabaseAuth(PROJECT, KEY, transport=transport)
            try:
                with pytest.raises(SupabaseAuthUnavailable) as exc:
                    await auth.sign_in(EMAIL, PASSWORD)
                assert "secret" not in str(exc.value)
            finally:
                await auth.close()
    run(scenario())


def test_invalid_inputs_never_send_requests():
    requests = []
    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(lambda r: requests.append(r)))
        try:
            for email, password in [("bad", PASSWORD), (EMAIL, "short"), ("a@b\n", PASSWORD)]:
                with pytest.raises(ValueError):
                    await auth.sign_in(email, password)
            with pytest.raises(ValueError):
                await auth.verify_signup(EMAIL, "١٢٣٤٥٦")
        finally:
            await auth.close()
    run(scenario())
    assert not requests


def test_token_identity_is_checked_by_provider_not_by_local_token_contents():
    calls = []
    def respond(request):
        calls.append(request)
        return httpx.Response(200, json={"id": USER_ID})
    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(respond))
        try:
            assert await auth.verified_user_id("opaque-token") == USER_ID
            with pytest.raises(SupabaseInvalidCredentials):
                await auth.verified_user_id("bad\ntoken")
        finally:
            await auth.close()
    run(scenario())
    assert len(calls) == 1
    assert calls[0].method == "GET" and calls[0].url.path == "/auth/v1/user"
    assert calls[0].headers["authorization"] == "Bearer opaque-token"


@pytest.mark.parametrize("status,exception", [(401, SupabaseInvalidCredentials), (403, SupabaseInvalidCredentials),
    (429, SupabaseRateLimited), (500, SupabaseAuthUnavailable)])
def test_identity_lookup_rejects_unverified_or_unavailable_sessions(status, exception):
    async def scenario():
        auth = SupabaseAuth(PROJECT, KEY, transport=httpx.MockTransport(lambda _: httpx.Response(status)))
        try:
            with pytest.raises(exception):
                await auth.verified_user_id("opaque-token")
        finally:
            await auth.close()
    run(scenario())


def test_config_loader_validates_and_is_explicitly_offline(tmp_path):
    path = tmp_path / "public.json"
    path.write_text(json.dumps({"project_url": PROJECT, "publishable_key": KEY}))
    requests = []
    auth = SupabaseAuth.from_public_config(path, transport=httpx.MockTransport(lambda r: requests.append(r)))
    run(auth.close())
    assert requests == []


@pytest.mark.parametrize("content", [
    '{}', '{"project_url": "https://exampleproject.supabase.co", "publishable_key": "sb_secret_abcdefghijkl"}',
    '{"project_url": "https://exampleproject.supabase.co", "publishable_key": "sb_publishable_abcdefghijklmnop", "password": "not-allowed"}',
    'not-json', 'x' * 8193,
])
def test_config_loader_rejects_invalid_or_secret_fields(tmp_path, content):
    path = tmp_path / "public.json"
    path.write_text(content)
    with pytest.raises(ValueError, match="configuration") as exc:
        SupabaseAuth.from_public_config(path)
    assert "not-allowed" not in str(exc.value)


def test_user_supplied_public_project_config_initializes_without_network():
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "supabase" / "project.public.json"
    config = json.loads(path.read_text())
    assert set(config) == {"project_url", "publishable_key"}
    auth = SupabaseAuth.from_public_config(path, transport=httpx.MockTransport(lambda _: pytest.fail("unexpected network")))
    run(auth.close())
