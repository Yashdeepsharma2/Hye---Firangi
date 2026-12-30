"""Bounded request intake tests with synthetic ASGI streams (no actual proxy)."""
import asyncio
import json
import uuid

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.errors import SafeErrorMiddleware
from app.core.request_bounds import BOUNDED_BODY_ROUTES, BOUNDED_POST_PATHS, MAX_BODY_BYTES, MAX_BODY_CHUNKS, RequestBoundsMiddleware
from app.main import create_app

SECRET = b"sensitive-password-otp-do-not-log"


def run(coro):
    return asyncio.run(coro)


def scope(path="/auth/login", *, headers=(), method="POST"):
    return {"type": "http", "method": method, "path": path, "headers": list(headers), "state": {}}


async def simulate(messages, *, path="/auth/login", headers=(), method="POST", downstream=None):
    sent, received = [], []
    queue = iter(messages)
    async def receive():
        message = next(queue)
        received.append(message)
        return message
    async def send(message):
        sent.append(message)
    async def app(inner_scope, inner_receive, inner_send):
        assert downstream is not None
        await downstream(inner_scope, inner_receive, inner_send)
    await SafeErrorMiddleware(RequestBoundsMiddleware(app))(scope(path, headers=headers, method=method), receive, send)
    return sent, received


@pytest.mark.parametrize("path", sorted(BOUNDED_POST_PATHS))
def test_oversized_declared_body_is_rejected_before_downstream(path):
    async def scenario():
        sent, received = await simulate([], path=path, headers=[(b"content-length", str(MAX_BODY_BYTES + 1).encode())])
        assert not received
        start, body = sent
        assert start["status"] == 413
        headers = dict(start["headers"])
        assert headers[b"cache-control"] == b"no-store" and headers[b"pragma"] == b"no-cache"
        result = json.loads(body["body"])
        assert result["error"]["code"] == "REQUEST_TOO_LARGE"
        assert result["error"]["request_id"] == headers[b"x-request-id"].decode()
        uuid.UUID(result["error"]["request_id"])
    run(scenario())


def test_stream_is_limited_without_content_length_and_input_not_echoed():
    async def scenario():
        messages = [{"type": "http.request", "body": SECRET + b"x" * (MAX_BODY_BYTES - len(SECRET)), "more_body": True},
                    {"type": "http.request", "body": b"x", "more_body": False}]
        sent, received = await simulate(messages)
        assert len(received) == 2 and sent[0]["status"] == 413
        assert SECRET not in sent[1]["body"]
    run(scenario())


def test_fragment_count_is_bounded_even_when_chunks_are_empty():
    async def scenario():
        messages = [{"type": "http.request", "body": b"", "more_body": True}] * (MAX_BODY_CHUNKS + 2)
        sent, received = await simulate(messages)
        assert sent[0]["status"] == 413 and len(received) == MAX_BODY_CHUNKS + 1
    run(scenario())


def test_exact_limit_and_chunked_body_are_replayed_once():
    async def scenario():
        data = SECRET + b"x" * (MAX_BODY_BYTES - len(SECRET))
        received_bodies = []
        async def downstream(_, receive, send):
            received_bodies.append(await receive())
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        sent, _ = await simulate([{"type": "http.request", "body": data[:10], "more_body": True},
                                  {"type": "http.request", "body": data[10:], "more_body": False}],
                                 headers=[(b"content-length", str(MAX_BODY_BYTES).encode())], downstream=downstream)
        assert received_bodies == [{"type": "http.request", "body": data, "more_body": False}]
        assert sent[0]["status"] == 204
    run(scenario())


@pytest.mark.parametrize("headers,body,status", [
    ([(b"content-length", b"1"), (b"Content-Length", b"1")], b"x", 400),
    ([(b"content-length", b"1"), (b"transfer-encoding", b"chunked")], b"x", 400),
    ([(b"content-length", b"-1")], b"", 400),
    ([(b"content-length", b"99999999999")], b"", 400),
    ([(b"content-length", b"2")], b"x", 400),
    ([(b"content-length", b"1")], b"xx", 400),
    ([(b"content-encoding", b"gzip")], b"x", 415),
    ([(b"content-encoding", b"identity"), (b"content-encoding", b"identity")], b"x", 415),
])
def test_invalid_framing_and_encoding_are_rejected(headers, body, status):
    sent, _ = run(simulate([{"type": "http.request", "body": body}], headers=headers))
    assert sent[0]["status"] == status and SECRET not in sent[1]["body"]


@pytest.mark.parametrize("body,headers", [
    (b'{"email":"one@example.com","email":"two@example.com"}', [(b"content-type", b"application/json")]),
    (br'{"email":"one@example.com","e\u006dail":"two@example.com"}', []),
    (b'{"nested":{"token":"a","token":"b"}}', [(b"content-type", b"application/problem+json")]),
])
def test_duplicate_json_keys_are_rejected_before_parsing(body, headers):
    sent, _ = run(simulate([{"type": "http.request", "body": body}], headers=headers))
    assert sent[0]["status"] == 400
    assert b"example.com" not in sent[1]["body"]


def test_duplicate_keys_in_non_json_content_are_not_preparsed():
    async def scenario():
        values = []
        async def downstream(_, receive, send):
            values.append((await receive())["body"])
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        body = b'{"a":1,"a":2}'
        sent, _ = await simulate([{"type": "http.request", "body": body}],
                                 headers=[(b"content-type", b"text/plain")], downstream=downstream)
        assert values == [body] and sent[0]["status"] == 204
    run(scenario())


def test_deeply_nested_json_is_rejected_without_echo():
    body = b'[' * 1500 + b'0' + b']' * 1500
    sent, _ = run(simulate([{"type": "http.request", "body": body}]))
    assert sent[0]["status"] == 400 and body not in sent[1]["body"]


def test_extremely_long_integer_does_not_cause_server_error():
    body = b'{"age":' + b'9' * 6000 + b'}'
    sent, _ = run(simulate([{"type": "http.request", "body": body}]))
    assert sent[0]["status"] == 400 and body not in sent[1]["body"]


def test_slow_body_timed_out_and_disconnect_does_not_call_handler(monkeypatch):
    import app.core.request_bounds as module
    async def scenario():
        called, sent = [], []
        async def waiting():
            await asyncio.Event().wait()
        async def downstream(*args):
            called.append(True)
        async def send(message):
            sent.append(message)
        monkeypatch.setattr(module, "BODY_TIMEOUT_SECONDS", 0.01)
        await SafeErrorMiddleware(RequestBoundsMiddleware(downstream))(scope(), waiting, send)
        assert not called and sent[0]["status"] == 408
        assert json.loads(sent[1]["body"])["error"]["code"] == "REQUEST_TIMEOUT"
        sent.clear()
        async def disconnected():
            return {"type": "http.disconnect"}
        await SafeErrorMiddleware(RequestBoundsMiddleware(downstream))(scope(), disconnected, send)
        assert not called and not sent
    run(scenario())


def test_cancelled_receive_propagates_without_handler_or_response():
    async def scenario():
        called, sent = [], []
        async def receive():
            raise asyncio.CancelledError()
        async def downstream(*args):
            called.append(True)
        async def send(message):
            sent.append(message)
        with pytest.raises(asyncio.CancelledError):
            await SafeErrorMiddleware(RequestBoundsMiddleware(downstream))(scope(), receive, send)
        assert not called and not sent
    run(scenario())


@pytest.mark.parametrize("path", ["/agent/chat", "/agent/step", "/tools/math", "/auth/logout", "/unknown"])
def test_non_body_parsing_or_independently_bounded_routes_are_not_pre_read(path):
    async def scenario():
        async def downstream(_, receive, send):
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        sent, received = await simulate([], path=path, downstream=downstream)
        assert not received and sent[0]["status"] == 204
    run(scenario())


def test_known_model_body_routes_are_explicitly_covered():
    app = create_app(Settings(_env_file=None))
    # A new FastAPI model-body endpoint fails this test until a bounded policy is chosen.
    routes = {(route.path, method) for route in app.routes if isinstance(route, APIRoute)
              and route.body_field is not None for method in route.methods}
    assert routes == {(path, method) for method, path in BOUNDED_BODY_ROUTES}


def test_openapi_advertises_bounded_intake_errors_for_all_covered_routes():
    app = create_app(Settings(_env_file=None))
    paths = app.openapi()["paths"]
    for method, path in BOUNDED_BODY_ROUTES:
        assert {"400", "408", "413", "415"} <= paths[path][method.lower()]["responses"].keys()


def test_concurrent_streams_do_not_mix_request_bodies():
    async def scenario():
        async def one(index):
            expected = ('{"client":%s}' % index).encode()
            actual = []
            async def downstream(_, receive, send):
                actual.append((await receive())["body"])
                await asyncio.sleep(0)
                await send({"type": "http.response.start", "status": 204, "headers": []})
                await send({"type": "http.response.body", "body": b""})
            sent, _ = await simulate([{"type": "http.request", "body": expected[:4], "more_body": True},
                                      {"type": "http.request", "body": expected[4:]}], downstream=downstream)
            assert actual == [expected] and sent[0]["status"] == 204
        await asyncio.gather(*(one(i) for i in range(40)))
    run(scenario())


def test_normal_auth_body_is_parsed_after_replay_and_http_errors_are_no_store():
    app = create_app(Settings(_env_file=None))
    client = TestClient(app)
    response = client.post("/auth/login", json={"email": "invalid", "password": "abc"})
    assert response.status_code == 422 and response.json()["error"]["code"] == "INVALID_REQUEST"
    response = client.post("/auth/login", content=SECRET * 1000, headers={"content-type": "application/json"})
    assert response.status_code == 413 and response.headers["cache-control"] == "no-store"
    assert SECRET.decode() not in response.text


def test_intake_rejections_never_log_request_content():
    import io
    import logging
    from app.core.logger import SafeJsonFormatter, get_logger
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(SafeJsonFormatter())
    logger = get_logger()
    logger.addHandler(handler)
    try:
        run(simulate([{"type": "http.request", "body": SECRET * 1000}]))
        run(simulate([{"type": "http.request", "body": b'{"password":"' + SECRET + b'","password":"x"}'}]))
    finally:
        logger.removeHandler(handler)
        handler.close()
    records = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert [record["error_code"] for record in records] == ["REQUEST_TOO_LARGE", "BAD_REQUEST"]
    assert SECRET.decode() not in stream.getvalue()


@pytest.mark.parametrize("headers", [
    [(b"content-type", b"application/json"), (b"Content-Type", b"text/plain")],
    [(b"transfer-encoding", b"chunked"), (b"Transfer-Encoding", b"chunked")],
    [(b"transfer-encoding", b"chunked, chunked")],
    [(b"transfer-encoding", b"gzip")],
    [(b"transfer-encoding", b"")],
])
def test_ambiguous_or_unsupported_headers_rejected_before_body(headers):
    sent, received = run(simulate([], headers=headers))
    assert not received and sent[0]["status"] == 400
    assert SECRET not in sent[1]["body"]


@pytest.mark.parametrize("constant", [b"NaN", b"Infinity", b"-Infinity"])
def test_nonstandard_json_constants_rejected_before_handler(constant):
    body = b'{"email":"private@example.com","other":' + constant + b'}'
    sent, _ = run(simulate([{"type": "http.request", "body": body}]))
    assert sent[0]["status"] == 400 and b"private@example.com" not in sent[1]["body"]


@pytest.mark.parametrize("more_body", [None, 0, 1, "false", b""])
def test_invalid_asgi_more_body_type_rejected(more_body):
    sent, _ = run(simulate([{"type": "http.request", "body": b"{}", "more_body": more_body}]))
    assert sent[0]["status"] == 400


def test_supported_chunked_header_and_absent_more_body_are_accepted():
    async def scenario():
        observed = []
        async def downstream(_, receive, send):
            observed.append((await receive())["body"])
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        sent, _ = await simulate([{"type": "http.request", "body": b"{}"}],
                                 headers=[(b"transfer-encoding", b" CHUNKED ")], downstream=downstream)
        assert sent[0]["status"] == 204 and observed == [b"{}"]
    run(scenario())


def test_http_rejects_duplicate_content_type_and_nonfinite_json_without_echo():
    app = create_app(Settings(_env_file=None))
    client = TestClient(app, client=("127.0.0.1", 1))
    responses = [
        client.post("/auth/login", content=b'{"email":"private@example.com"}',
                    headers=[("Content-Type", "application/json"), ("Content-Type", "text/plain")]),
        client.post("/auth/login", content=b'{"email":"private@example.com","extra":NaN}',
                    headers={"Content-Type": "application/json"}),
    ]
    for response in responses:
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "BAD_REQUEST"
        assert "private@example.com" not in response.text
        assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("number", [b"1e999", b"-1e999", b"1.7976931348623159e308", b"1E+99999"])
def test_overflowing_json_floats_are_rejected_before_handler(number):
    body = b'{"email":"private@example.com","nested":[' + number + b']}'
    sent, _ = run(simulate([{"type": "http.request", "body": body}]))
    assert sent[0]["status"] == 400 and b"private@example.com" not in sent[1]["body"]


def test_finite_json_floats_still_reach_handler_unchanged():
    async def scenario():
        observed = []
        body = b'{"finite":[1e308,-1.5,0.1,5e-324]}'
        async def downstream(_, receive, send):
            observed.append((await receive())["body"])
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        sent, _ = await simulate([{"type": "http.request", "body": body}], downstream=downstream)
        assert sent[0]["status"] == 204 and observed == [body]
    run(scenario())


def test_http_rejects_overflowing_json_float_without_echo():
    app = create_app(Settings(_env_file=None))
    response = TestClient(app, client=("127.0.0.1", 1)).post(
        "/auth/login", content=b'{"email":"private@example.com","extra":1e999}',
        headers={"content-type": "application/json"})
    assert response.status_code == 400 and response.json()["error"]["code"] == "BAD_REQUEST"
    assert "private@example.com" not in response.text and response.headers["cache-control"] == "no-store"
