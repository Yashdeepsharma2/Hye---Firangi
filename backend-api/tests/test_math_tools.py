"""Authenticated bounded calculator: fake sessions/limiter, no live database or provider."""
import asyncio

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.active_session import require_active_session
from app.main import create_app
from app.routes.math_tools import _MAX_BODY, _read_payload
from test_integrity_gate import principal
from test_session_transfer import FakeLimiter
from test_signup_verification import run


@pytest.fixture
def client_and_limiter():
    app = create_app(Settings(_env_file=None))
    app.dependency_overrides[require_active_session] = lambda: principal()
    limiter = FakeLimiter()
    app.state.rate_limiter = limiter
    return TestClient(app, client=("127.0.0.1", 1)), limiter, app


@pytest.mark.parametrize("payload,answer", [
    ({"kind": "arithmetic", "language": "en", "expression": "(2+3)*4"}, "20"),
    ({"kind": "linear", "language": "en", "a": "2", "b": "4", "c": "10"}, "3"),
    ({"kind": "linear", "language": "en", "a": "-2", "b": "-4", "c": "10"}, "-7"),
    ({"kind": "linear", "language": "en", "a": "0", "b": "-2", "c": "-2"}, "All real numbers"),
    ({"kind": "linear", "language": "hi", "a": "0", "b": "1", "c": "2"}, "कोई हल नहीं"),
    ({"kind": "percentage", "language": "en", "part": "1", "whole": "4"}, "25%"),
    ({"kind": "gst", "language": "en", "amount": "100", "rate_percent": "18", "inclusive": False}, "118.00"),
    ({"kind": "gst", "language": "hi", "amount": "118", "rate_percent": "18", "inclusive": True}, "118.00"),
    ({"kind": "emi", "language": "en", "principal": "1200", "annual_rate_percent": "0", "months": 12}, "100.00"),
])
def test_supported_calculations_are_bounded_authenticated_and_not_cached(client_and_limiter, payload, answer):
    client, limiter, _ = client_and_limiter
    response = client.post("/tools/math", json=payload)
    assert response.status_code == 200 and response.json()["answer"] == answer
    assert response.json()["steps"] and response.json()["spoken_text"]
    assert response.headers["cache-control"] == "no-store"
    assert limiter.calls == ["math"]
    if payload["kind"] in ("gst", "emi"):
        assert ("कर सलाह नहीं" if payload["language"] == "hi" else "not financial or tax advice") in response.json()["notice"]


def test_authentication_and_rate_guard_are_required(client_and_limiter):
    client, limiter, app = client_and_limiter
    payload = {"kind": "arithmetic", "language": "en", "expression": "2+2"}
    limiter.deny = "math"
    response = client.post("/tools/math", json=payload)
    assert response.status_code == 429 and response.headers["retry-after"] == "9"
    app.state.rate_limiter = None
    assert client.post("/tools/math", json=payload).status_code == 503
    app.dependency_overrides.clear()
    assert client.post("/tools/math", json=payload).status_code == 401


def test_owner_token_is_not_a_user_session():
    from pydantic import SecretStr
    from app.core.active_session import ActiveSessionGuard
    from test_active_session import GuardDB
    from test_login import SECRET
    from test_session_cleanup_guards import owner_doc, owner_token
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard = ActiveSessionGuard(GuardDB([]), secret=SecretStr(SECRET))
    app.state.rate_limiter = FakeLimiter()
    client = TestClient(app, client=("127.0.0.1", 1))
    response = client.post("/tools/math", headers={"Authorization": f"Bearer {owner_token(owner_doc())}"},
                           json={"kind": "arithmetic", "language": "en", "expression": "2+2"})
    assert response.status_code == 401


@pytest.mark.parametrize("payload,status", [
    ({"kind": "arithmetic", "language": "en", "expression": "1/0"}, 400),
    ({"kind": "arithmetic", "language": "en", "expression": "__import__('os')"}, 400),
    ({"kind": "arithmetic", "language": "en", "expression": "9**9"}, 400),
    ({"kind": "percentage", "language": "en", "part": "1", "whole": "0"}, 400),
    ({"kind": "linear", "language": "en", "a": "--1", "b": "1", "c": "2"}, 400),
    ({"kind": "gst", "language": "en", "amount": "1.999", "rate_percent": "10", "inclusive": False}, 400),
    ({"kind": "emi", "language": "en", "principal": "1", "annual_rate_percent": "1", "months": True}, 422),
    ({"kind": "gst", "language": "en", "amount": "10", "rate_percent": "1", "inclusive": "false"}, 422),
    ({"kind": "arithmetic", "language": "hinglish", "expression": "2"}, 422),
    ({"kind": "arithmetic", "language": "en", "expression": "1", "key": "private"}, 422),
    ({"kind": "unknown", "language": "en", "value": "private"}, 422),
])
def test_invalid_inputs_fail_without_echoing_input(client_and_limiter, payload, status):
    response = client_and_limiter[0].post("/tools/math", json=payload)
    assert response.status_code == status
    assert "private" not in response.text and "__import__" not in response.text


def test_request_size_format_and_duplicate_keys(client_and_limiter):
    client = client_and_limiter[0]
    oversized = client.post("/tools/math", content=b"x" * (_MAX_BODY + 1), headers={"content-type": "application/json"})
    assert oversized.status_code == 413 and oversized.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    media = client.post("/tools/math", content=b"{}", headers={"content-type": "text/plain"})
    assert media.status_code == 415 and media.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert client.post("/tools/math", content=b"{}", headers={"content-type": "application/json", "content-encoding": "gzip"}).status_code == 415
    assert client.post("/tools/math", content=b' {"kind":"arithmetic","kind":"emi"}', headers={"content-type": "application/json"}).status_code == 400
    assert client.post("/tools/math", content=b"\xff", headers={"content-type": "application/json"}).status_code == 400
    assert client.post("/tools/math", content=b'{"x":NaN}', headers={"content-type": "application/json"}).status_code == 400


def test_streaming_limit_without_content_length():
    from starlette.datastructures import Headers
    class Request:
        scope = {"headers": [(b"content-type", b"application/json")]}
        headers = Headers(raw=scope["headers"])
        def __init__(self):
            self.chunks = iter([{"type": "http.request", "body": b"x" * _MAX_BODY, "more_body": True},
                                {"type": "http.request", "body": b"x", "more_body": False}])
        async def receive(self):
            return next(self.chunks)
    async def scenario():
        with pytest.raises(HTTPException) as exc:
            await _read_payload(Request())
        assert exc.value.status_code == 413
    run(scenario())


def test_body_timeout_is_safe_and_does_not_retry(client_and_limiter, monkeypatch):
    import app.routes.math_tools as module
    calls = []
    async def slow(_):
        calls.append(1)
        await asyncio.Event().wait()
    monkeypatch.setattr(module, "_read_payload", slow)
    monkeypatch.setattr(module, "_BODY_TIMEOUT", 0.01)
    response = client_and_limiter[0].post("/tools/math", json={})
    assert response.status_code == 408 and calls == [1]
    assert response.json()["error"]["code"] == "REQUEST_TIMEOUT"


def test_openapi_describes_the_manually_bounded_body(client_and_limiter):
    app = client_and_limiter[2]
    operation = app.openapi()["paths"]["/tools/math"]["post"]
    body = operation["requestBody"]
    assert body["required"] is True
    schema = body["content"]["application/json"]["schema"]
    assert schema["discriminator"]["propertyName"] == "kind"
    assert {branch["properties"]["kind"]["const"] for branch in schema["oneOf"]} == {
        "arithmetic", "linear", "percentage", "gst", "emi"}
    assert all(branch["additionalProperties"] is False and "kind" in branch["required"] for branch in schema["oneOf"])
    assert "security" in operation
    assert operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/MathResponse")
    assert {"answer", "steps", "spoken_text", "notice", "approximate"} <= set(app.openapi()["components"]["schemas"]["MathResponse"]["required"])
    assert {"400", "401", "408", "413", "415", "422", "429", "503"} <= operation["responses"].keys()


def test_math_errors_are_not_cacheable(client_and_limiter):
    client, limiter, _ = client_and_limiter
    cases = [client.post("/tools/math", json={}),
             client.post("/tools/math", content=b"x", headers={"content-type": "text/plain"})]
    limiter.deny = "math"
    cases.append(client.post("/tools/math", json={}))
    for response in cases:
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["pragma"] == "no-cache"


def test_approximation_is_included_in_api_contract(client_and_limiter):
    client = client_and_limiter[0]
    for expression, expected in [("1/3", True), ("1/2", False), ("(1/3)*3", True)]:
        response = client.post("/tools/math", json={"kind": "arithmetic", "language": "en", "expression": expression})
        assert response.status_code == 200 and response.json()["approximate"] is expected
        if expected:
            assert "≈" in response.json()["steps"][0]


def test_emi_half_paise_rounding_is_preserved_through_http(client_and_limiter):
    response = client_and_limiter[0].post("/tools/math", json={"kind": "emi", "language": "en",
                                    "principal": "3.00", "annual_rate_percent": "2", "months": 1})
    assert response.status_code == 200
    assert response.json()["answer"] == "3.01" and response.json()["approximate"] is True


@pytest.mark.parametrize("headers,chunks,expected", [
    ([(b"content-type", b"application/json"), (b"content-type", b"application/json")], [], 400),
    ([(b"content-type", b"application/json"), (b"content-encoding", b"identity"), (b"content-encoding", b"gzip")], [], 415),
    ([(b"content-type", b"application/json"), (b"content-length", b"2"), (b"content-length", b"2")], [], 400),
    ([(b"content-type", b"application/json"), (b"content-length", b"2"), (b"transfer-encoding", b"chunked")], [], 400),
    ([(b"content-type", b"application/json"), (b"transfer-encoding", b"chunked"), (b"transfer-encoding", b"chunked")], [], 400),
    ([(b"content-type", b"application/json"), (b"transfer-encoding", b"gzip, chunked")], [], 400),
    ([(b"content-type", b"application/json"), (b"content-length", b"1")], [b"{}"], 400),
    ([(b"content-type", b"application/json"), (b"content-length", b"3")], [b"{}"], 400),
    ([(b"content-type", b"application/json")], [b""] * 1025, 413),
    ([(b"content-type", b"application/json")], [b"x" * _MAX_BODY, b"x"], 413),
])
def test_stream_framing_limits_are_strict(headers, chunks, expected):
    from starlette.datastructures import Headers
    class Request:
        def __init__(self):
            self.scope = {"headers": headers}
            self.headers = Headers(raw=headers)
            self.messages = iter([{"type": "http.request", "body": chunk, "more_body": i < len(chunks) - 1}
                                  for i, chunk in enumerate(chunks)])
        async def receive(self):
            return next(self.messages)
    async def scenario():
        with pytest.raises(HTTPException) as error:
            await _read_payload(Request())
        assert error.value.status_code == expected
    run(scenario())


def test_disconnected_math_request_never_computes():
    from starlette.datastructures import Headers
    class Request:
        scope = {"headers": [(b"content-type", b"application/json")]}
        headers = Headers(raw=scope["headers"])
        async def receive(self):
            return {"type": "http.disconnect"}
    async def scenario():
        with pytest.raises(HTTPException) as error:
            await _read_payload(Request())
        assert error.value.status_code == 400
    run(scenario())


def test_fragmented_valid_math_json_is_accepted():
    from starlette.datastructures import Headers
    class Request:
        scope = {"headers": [(b"content-type", b"application/json"), (b"content-encoding", b"identity")]}
        headers = Headers(raw=scope["headers"])
        def __init__(self):
            self.messages = iter([{"type": "http.request", "body": b'{"kind":', "more_body": True},
                                  {"type": "http.request", "body": b'"arithmetic"}', "more_body": False}])
        async def receive(self):
            return next(self.messages)
    assert run(_read_payload(Request())) == {"kind": "arithmetic"}


@pytest.mark.parametrize("payload,status", [
    ({"kind": "percentage", "language": "en", "part": "1", "whole": "0.000000"}, 400),
    ({"kind": "percentage", "language": "en", "part": "0", "whole": "0.000001"}, 200),
    ({"kind": "gst", "language": "en", "amount": "1000000000", "rate_percent": "100.000000", "inclusive": False}, 200),
    ({"kind": "gst", "language": "en", "amount": "1000000000.01", "rate_percent": "18", "inclusive": False}, 400),
    ({"kind": "gst", "language": "en", "amount": "0.001", "rate_percent": "18", "inclusive": False}, 400),
    ({"kind": "gst", "language": "en", "amount": "0", "rate_percent": "100.000001", "inclusive": False}, 400),
    ({"kind": "emi", "language": "en", "principal": "0.00", "annual_rate_percent": "0", "months": 12}, 400),
    ({"kind": "emi", "language": "en", "principal": "0.01", "annual_rate_percent": "0", "months": 360}, 200),
    ({"kind": "emi", "language": "en", "principal": "1000000000.01", "annual_rate_percent": "0", "months": 12}, 400),
    ({"kind": "emi", "language": "en", "principal": "1", "annual_rate_percent": "100.000001", "months": 12}, 400),
])
def test_financial_and_percentage_boundaries_match_android_form_examples(client_and_limiter, payload, status):
    response = client_and_limiter[0].post("/tools/math", json=payload)
    assert response.status_code == status
    if status == 200:
        data = response.json()
        assert isinstance(data["answer"], str) and isinstance(data["approximate"], bool)
        assert 1 <= len(data["steps"]) <= 10 and all(isinstance(step, str) for step in data["steps"])


@pytest.mark.parametrize("number", [b"1e999", b"-1e999", b"1.7976931348623159e308"])
def test_math_rejects_overflowing_json_numbers_before_validation(client_and_limiter, number):
    body = b'{"kind":"arithmetic","language":"en","expression":"2+2","extra":[' + number + b']}'
    response = client_and_limiter[0].post("/tools/math", content=body, headers={"content-type": "application/json"})
    assert response.status_code == 400 and response.json()["error"]["code"] == "BAD_REQUEST"
    assert "2+2" not in response.text and response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("language,expression", [
    ("en", "What is the capital of India?"),
    ("hi", "भारत की राजधानी क्या है?"),
    ("en", "Explain why 2+2=4"),
    ("hi", "दो और दो कितने होते हैं?"),
    ("en", "sqrt(9)"),
    ("en", "2**3"),
    ("en", "9//2"),
    ("en", "x+1"),
    ("en", "2 < 3"),
    ("en", "1e3"),
    ("en", "१२+२"),
])
def test_general_questions_and_unsupported_expressions_do_not_become_answers(client_and_limiter, language, expression):
    response = client_and_limiter[0].post("/tools/math", json={
        "kind": "arithmetic", "language": language, "expression": expression,
    })
    assert response.status_code == 400
    payload = response.json()
    assert set(payload) == {"error"}
    assert set(payload["error"]) == {"code", "message", "request_id"}
    assert payload["error"]["code"] == "BAD_REQUEST"
    assert payload["error"]["message"] == "The request could not be processed."
    # A generated UUID may coincidentally contain short expressions such as
    # "1e3"; check its format/header rather than treating it as echoed input.
    import uuid
    request_id = payload["error"]["request_id"]
    assert str(uuid.UUID(request_id, version=4)) == request_id
    assert response.headers["x-request-id"] == request_id
    assert response.headers["cache-control"] == "no-store"


def test_short_expression_can_coincide_with_generated_request_id(client_and_limiter, monkeypatch):
    import uuid
    monkeypatch.setattr("app.core.errors.uuid.uuid4", lambda: uuid.UUID("1e300000-0000-4000-8000-000000000000"))
    response = client_and_limiter[0].post("/tools/math", json={
        "kind": "arithmetic", "language": "en", "expression": "1e3",
    })
    assert response.status_code == 400
    assert response.json() == {"error": {"code": "BAD_REQUEST", "message": "The request could not be processed.",
                                          "request_id": "1e300000-0000-4000-8000-000000000000"}}


@pytest.mark.parametrize("payload", [
    {"kind": "question", "language": "en", "question": "PRIVATE what is the weather?"},
    {"kind": "arithmetic", "language": "en", "question": "PRIVATE what is the weather?"},
    {"kind": "arithmetic", "language": "hi", "expression": "2+2", "question": "PRIVATE भारत?"},
])
def test_general_question_schema_is_rejected_before_calculator_dispatch(client_and_limiter, monkeypatch, payload):
    import app.routes.math_tools as module
    def unexpected(*args, **kwargs):
        pytest.fail("invalid request reached calculator")
    for name in ("arithmetic", "linear_equation", "percentage", "gst", "emi"):
        monkeypatch.setattr(module.study_math, name, unexpected)
    response = client_and_limiter[0].post("/tools/math", json=payload)
    assert response.status_code == 422
    assert "PRIVATE" not in response.text
    assert "answer" not in response.json() and "spoken_text" not in response.json()
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("payload", [
    {"kind": "gst", "amount": "118", "rate_percent": "18", "inclusive": True},
    {"kind": "gst", "amount": "100", "rate_percent": "18", "inclusive": False},
    {"kind": "emi", "principal": "1200", "annual_rate_percent": "0", "months": 12},
    {"kind": "emi", "principal": "100000", "annual_rate_percent": "12", "months": 12},
])
def test_financial_formula_explanations_remain_bounded_and_include_notice(client_and_limiter, language, payload):
    response = client_and_limiter[0].post("/tools/math", json={**payload, "language": language})
    assert response.status_code == 200
    body = response.json()
    assert 1 <= len(body["steps"]) <= 10
    assert all(0 < len(step) <= 512 for step in body["steps"])
    assert ("कर सलाह नहीं" if language == "hi" else "not financial or tax advice") in body["notice"]
    assert response.headers["cache-control"] == "no-store"
