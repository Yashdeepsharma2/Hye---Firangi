"""Pinned SDK against an isolated synthetic loopback HTTP server, never a live provider.

Agent routes remain disabled. These tests do not establish Gemini behavior,
privacy, charge semantics, distributed quota or production network controls.
"""
import asyncio
import json

import pytest
from google import genai
from pydantic import SecretStr

from app.services.gemini_gateway import GatewayUnavailable, GeminiGateway, KeyPool, Routing
from test_quota_gemini import chat


@pytest.mark.parametrize("outcome,expected_available", [
    (400, True), (401, False), (403, False), (429, False), (500, True), (503, True),
])
def test_real_sdk_loopback_statuses_are_generic_single_attempt(monkeypatch, outcome, expected_available):
    async def scenario():
        requests = []
        async def serve(reader, writer):
            try:
                headers = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 3)
                length = next((int(line.split(b":", 1)[1].strip()) for line in headers.split(b"\r\n")
                               if line.lower().startswith(b"content-length:")), 0)
                body = await asyncio.wait_for(reader.readexactly(length), 3)
                requests.append((headers, body))
                data = json.dumps({"error": {"code": outcome, "message": "synthetic-private-provider-message",
                                              "status": "ERROR"}}).encode()
                writer.write(f"HTTP/1.1 {outcome} Error\r\nContent-Type: application/json\r\nContent-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)
                await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()
        server = await asyncio.start_server(serve, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        original = genai.Client
        def local_client(**kwargs):
            # Preserve production options while forcing all traffic to this test server.
            kwargs["http_options"].base_url = f"http://127.0.0.1:{port}"
            return original(**kwargs)
        monkeypatch.setattr("app.services.gemini_gateway.genai.Client", local_client)
        pool = KeyPool(SecretStr("synthetic-key"))
        gateway = GeminiGateway(pool, Routing("chat-model", "step-model", timeout_seconds=3))
        try:
            with pytest.raises(GatewayUnavailable) as error:
                await gateway.chat(chat("synthetic-private-prompt"))
            assert "synthetic" not in str(error.value)
            assert len(requests) == 1
            headers, body = requests[0]
            assert b"POST " in headers and b"generateContent" in headers
            assert b"synthetic-private-prompt" in body
            if expected_available:
                lease = pool.acquire()
                pool.release(lease, "ok")
            else:
                with pytest.raises(GatewayUnavailable): pool.acquire()
        finally:
            server.close()
            await server.wait_closed()
    asyncio.run(scenario())


def test_real_sdk_loopback_timeout_does_not_replay_request(monkeypatch):
    async def scenario():
        arrived = asyncio.Event()
        unblock = asyncio.Event()
        handlers = set()
        calls = []
        async def serve(reader, writer):
            task = asyncio.current_task()
            handlers.add(task)
            try:
                headers = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 3)
                length = next((int(line.split(b":", 1)[1].strip()) for line in headers.split(b"\r\n")
                               if line.lower().startswith(b"content-length:")), 0)
                await asyncio.wait_for(reader.readexactly(length), 3)
                calls.append(1)
                arrived.set()
                await unblock.wait()
            finally:
                writer.close()
                await writer.wait_closed()
                handlers.discard(task)
        server = await asyncio.start_server(serve, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        original = genai.Client
        def local_client(**kwargs):
            kwargs["http_options"].base_url = f"http://127.0.0.1:{port}"
            return original(**kwargs)
        monkeypatch.setattr("app.services.gemini_gateway.genai.Client", local_client)
        pool = KeyPool(SecretStr("synthetic-key"))
        gateway = GeminiGateway(pool, Routing("chat-model", "step-model", timeout_seconds=1))
        try:
            task = asyncio.create_task(gateway.chat(chat("synthetic-private-prompt")))
            await asyncio.wait_for(arrived.wait(), 3)
            with pytest.raises(GatewayUnavailable): await task
            assert len(calls) == 1
            lease = pool.acquire()
            pool.release(lease, "ok")
        finally:
            unblock.set()
            server.close()
            await server.wait_closed()
            await asyncio.gather(*list(handlers))
    asyncio.run(scenario())


@pytest.mark.parametrize("response,expected", [
    ({"candidates": [{"content": {"role": "model", "parts": [{"text": '{"reply":"hello"}'}]}, "finishReason": "STOP"}]}, "hello"),
    ({"candidates": [{"content": {"role": "model", "parts": [{"text": '{"reply":"private","reply":"second"}'}]}, "finishReason": "STOP"}]}, None),
    ({"candidates": [{"content": {"role": "model", "parts": [{"text": '{"reply":"private"}'}]}, "finishReason": "MAX_TOKENS"}]}, None),
    ({"candidates": []}, None),
])
def test_real_sdk_loopback_success_and_invalid_responses(monkeypatch, response, expected):
    async def scenario():
        calls = []
        async def serve(reader, writer):
            try:
                headers = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 3)
                length = next((int(line.split(b":", 1)[1].strip()) for line in headers.split(b"\r\n")
                               if line.lower().startswith(b"content-length:")), 0)
                await asyncio.wait_for(reader.readexactly(length), 3)
                calls.append(1)
                data = json.dumps(response).encode()
                writer.write(f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)
                await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()
        server = await asyncio.start_server(serve, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        original = genai.Client
        def local_client(**kwargs):
            kwargs["http_options"].base_url = f"http://127.0.0.1:{port}"
            return original(**kwargs)
        monkeypatch.setattr("app.services.gemini_gateway.genai.Client", local_client)
        gateway = GeminiGateway(KeyPool(SecretStr("synthetic-key")), Routing("chat-model", "step-model", timeout_seconds=3))
        try:
            if expected is None:
                with pytest.raises(GatewayUnavailable) as error:
                    await gateway.chat(chat("synthetic-private-prompt"))
                assert "private" not in str(error.value)
            else:
                assert (await gateway.chat(chat())).reply == expected
            assert len(calls) == 1
        finally:
            server.close()
            await server.wait_closed()
    asyncio.run(scenario())
