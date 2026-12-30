"""Loopback Uvicorn smoke test: not a reverse-proxy or public-network test."""
import socket
import threading
import time

import httpx
import pytest
import uvicorn

from app.config import Settings
from app.core.request_bounds import MAX_BODY_BYTES
from app.main import create_app


@pytest.fixture
def server_url():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    port = sock.getsockname()[1]
    config = uvicorn.Config(create_app(Settings(_env_file=None)), lifespan="off", ws="none", access_log=False, log_config=None)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 5
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not server.started:
            raise RuntimeError("Loopback test server failed to start")
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        sock.close()
        if thread.is_alive():
            raise RuntimeError("Loopback test server failed to stop")


def test_uvicorn_handles_bounded_content_length_and_chunked_requests(server_url):
    with httpx.Client(base_url=server_url, trust_env=False, timeout=5) as client:
        duplicate = client.post("/auth/login", content=b'{"email":"private@example.com","email":"x"}',
                                headers={"content-type": "application/json"})
        assert duplicate.status_code == 400 and "private@example.com" not in duplicate.text
        large = client.post("/auth/login", content=b"x" * (MAX_BODY_BYTES + 1),
                            headers={"content-type": "application/json"})
        assert large.status_code == 413
        chunked = client.post("/auth/login", content=iter([b"x" * MAX_BODY_BYTES, b"y"]),
                              headers={"content-type": "application/json"})
        assert chunked.status_code == 413
        small = client.post("/auth/login", json={})
        assert small.status_code == 422
        for response in (duplicate, large, chunked, small):
            assert response.headers["cache-control"] == "no-store"
            assert response.headers["x-request-id"] == response.json()["error"]["request_id"]
