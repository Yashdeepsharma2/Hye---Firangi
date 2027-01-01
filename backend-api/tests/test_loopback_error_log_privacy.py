"""Synthetic loopback server checks, not an audit of a production log pipeline."""
import logging
import socket
import threading
import time

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
import httpx
import pytest
import uvicorn

from app.config import Settings
from app.core.logger import SafeJsonFormatter, get_logger
from app.main import create_app


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []
        self.records = []
        self.setFormatter(logging.Formatter("%(levelname)s %(message)s"))

    def emit(self, record):
        self.records.append((record.name, getattr(record, "event", None)))
        self.lines.append(self.format(record))


def test_uvicorn_loopback_errors_do_not_log_synthetic_request_secrets():
    # Each value is a synthetic canary, not a credential. This intentionally
    # exercises Uvicorn's own error logger as well as the application logger.
    marker = "SYNTHETIC_PRIVATE_CANARY_9f2d1"
    app = create_app(Settings(_env_file=None))

    @app.post("/test-log-privacy/crash")
    async def crash():
        raise RuntimeError(marker)

    @app.get("/test-log-privacy/handled")
    async def handled():
        raise HTTPException(status_code=400, detail={"code": marker, "secret": marker},
                            headers={"X-Private": marker})

    @app.get("/test-log-privacy/stream")
    async def stream():
        async def body():
            yield b"safe-prefix"
            raise RuntimeError(marker)
        return StreamingResponse(body())

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    loggers = [logging.getLogger("uvicorn.error"), logging.getLogger("uvicorn.access")]
    capture, app_capture = Capture(), Capture()
    app_capture.setFormatter(SafeJsonFormatter())
    app_logger = get_logger()
    app_logger.addHandler(app_capture)
    for logger in loggers:
        logger.addHandler(capture)
    server = uvicorn.Server(uvicorn.Config(app, lifespan="off", ws="none", access_log=False,
                                           proxy_headers=False, log_config=None))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 5
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert server.started, "Loopback server failed to start"
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        with httpx.Client(base_url=url, trust_env=False, timeout=5) as client:
            headers = {"Authorization": "Bearer " + marker, "Cookie": "session=" + marker}
            handled_response = client.get("/test-log-privacy/handled?token=" + marker, headers=headers)
            assert handled_response.status_code == 400
            crashed = client.post("/test-log-privacy/crash?token=" + marker,
                                  headers=headers, content=marker)
            assert crashed.status_code == 500
            missing = client.get("/not-found-" + marker + "?token=" + marker, headers=headers)
            assert missing.status_code == 404
            invalid = client.post("/auth/login?token=" + marker, headers=headers, json={"email": marker})
            assert invalid.status_code == 422
            for response in (handled_response, crashed, missing, invalid):
                assert marker not in response.text
                assert marker not in str(response.headers)
                assert response.headers["cache-control"] == "no-store"
            with pytest.raises(httpx.RemoteProtocolError):
                with client.stream("GET", "/test-log-privacy/stream?token=" + marker, headers=headers) as response:
                    assert response.status_code == 200
                    assert response.headers["cache-control"] == "no-store"
                    b"".join(response.iter_bytes())
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        sock.close()
        for logger in loggers:
            logger.removeHandler(capture)
        app_logger.removeHandler(app_capture)
        assert not thread.is_alive(), "Loopback server failed to stop"
    combined = "\n".join(capture.lines + app_capture.lines)
    assert "Response failed after it started" in combined
    assert ("firangi", "unhandled_error") in app_capture.records
    assert ("firangi", "validation_error") in app_capture.records
    assert not any(name == "uvicorn.access" for name, _ in capture.records)
    assert marker not in combined
