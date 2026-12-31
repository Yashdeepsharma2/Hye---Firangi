"""Loopback proxy-header semantics, not a deployed reverse-proxy certification."""
from contextlib import contextmanager
import socket
import threading
import time

from fastapi import FastAPI, Request
import httpx
import pytest
import uvicorn

from app.core.rate_limiter import Decision, enforce_rate_limit


@contextmanager
def loopback_server(*, proxy_headers, trusted):
    observed = []
    app = FastAPI()

    class Limiter:
        async def check(self, action, *, ip, email):
            observed.append((action, ip, email))
            return Decision(True)

    app.state.rate_limiter = Limiter()

    @app.get("/probe")
    async def probe(request: Request):
        await enforce_rate_limit(request, "login", email="synthetic@example.com")
        return {"ok": True}

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    config = uvicorn.Config(app, lifespan="off", ws="none", access_log=False, log_config=None,
                            proxy_headers=proxy_headers, forwarded_allow_ips=trusted)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 5
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not server.started:
            raise RuntimeError("Synthetic loopback server failed to start")
        yield f"http://127.0.0.1:{sock.getsockname()[1]}", observed
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        sock.close()
        if thread.is_alive():
            raise RuntimeError("Synthetic loopback server failed to stop")


@pytest.mark.parametrize("proxy_headers,trusted,expected", [
    (False, "127.0.0.1", "127.0.0.1"),
    (True, "192.0.2.9", "127.0.0.1"),
    # Explicitly trusted loopback simulates a correctly isolated trusted proxy.
    (True, "127.0.0.1", "198.51.100.7"),
])
def test_rate_limit_peer_with_forwarded_header(proxy_headers, trusted, expected):
    with loopback_server(proxy_headers=proxy_headers, trusted=trusted) as (url, observed):
        with httpx.Client(base_url=url, trust_env=False, timeout=5) as client:
            response = client.get("/probe", headers={"X-Forwarded-For": "198.51.100.7"})
            assert response.status_code == 200
        assert observed == [("login", expected, "synthetic@example.com")]
