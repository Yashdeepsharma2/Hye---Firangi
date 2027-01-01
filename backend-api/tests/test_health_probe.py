"""Probe behavior over synthetic loopback HTTP; no real hosting or TLS endpoint."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

PATH = Path(__file__).resolve().parents[1] / "tools/health_probe.py"
spec = importlib.util.spec_from_file_location("health_probe", PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
CANARY = "synthetic-private-url-and-body"


class Handler(BaseHTTPRequestHandler):
    code = 200
    payload = b'{}'
    content_type = "application/json"
    visits = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.__class__.visits.append(self.path)
        self.send_response(self.code)
        self.send_header("Content-Type", self.content_type)
        if self.code == 302:
            self.send_header("Location", "/redirect-target")
        self.send_header("Content-Length", str(len(self.payload)))
        self.end_headers()
        self.wfile.write(self.payload)


@pytest.fixture
def server():
    Handler.code, Handler.payload, Handler.content_type, Handler.visits = 200, b'{}', "application/json", []
    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{http.server_port}/health"
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=3)


def run_cli(url, *, allow=True, extra_env=None):
    env = os.environ.copy()
    env.pop("SSL_CERT_FILE", None)
    env.pop("SSL_CERT_DIR", None)
    if extra_env:
        env.update(extra_env)
    env["FIRANGI_HEALTH_URL"] = url
    # Proxy variables must not intercept loopback probes.
    env["HTTP_PROXY"] = "http://127.0.0.1:1"
    command = [sys.executable, str(PATH)] + (["--allow-loopback-http"] if allow else [])
    return subprocess.run(command, env=env, text=True, capture_output=True, timeout=10)


def payload(status="ok", maintenance=False):
    return json.dumps({"status": status, "maintenance": maintenance, "uptime_seconds": 5,
                       "min_required_version": None}).encode()


@pytest.mark.parametrize("status,maintenance,expected,code", [
    ("ok", False, "healthy", 0), ("maintenance", True, "maintenance", 2),
    ("ok", True, "unavailable", 1), ("maintenance", False, "unavailable", 1),
])
def test_real_loopback_http_and_machine_readable_exit(server, status, maintenance, expected, code):
    Handler.payload = payload(status, maintenance)
    result = run_cli(server)
    assert result.returncode == code
    assert json.loads(result.stdout) == {"event": "health_probe", "result": expected}
    assert result.stderr == ""


@pytest.mark.parametrize("body,content_type,code", [
    (b'{"status":"ok","status":"ok","maintenance":false,"uptime_seconds":1}', "application/json", 200),
    (b'{"status":"ok","maintenance":false,"uptime_seconds":true}', "application/json", 200),
    (b'{"status":"ok","maintenance":false,"uptime_seconds":1}', "application/json", 200),
    (b'{"status":"ok","maintenance":false,"uptime_seconds":1,"x":NaN}', "application/json", 200),
    (b'x' * 4097, "application/json", 200),
    (b'<html>failure</html>', "text/html", 200),
    (b'{}', "application/json", 503),
])
def test_malformed_oversized_wrong_media_and_unavailable_fail_closed(server, body, content_type, code):
    Handler.payload, Handler.content_type, Handler.code = body, content_type, code
    result = run_cli(server)
    assert result.returncode == 1
    assert json.loads(result.stdout)["result"] == "unavailable"
    assert result.stderr == ""


def test_redirect_is_never_followed(server):
    Handler.code = 302
    result = run_cli(server)
    assert result.returncode == 1
    assert Handler.visits == ["/health"]


@pytest.mark.parametrize("url", [
    "", "http://example.invalid/health", "http://localhost/health", "file:///health",
    "https://name:secret@example.invalid/health", "https://example.invalid/health?code=" + CANARY,
    "https://example.invalid/health#" + CANARY, "https://example.invalid/not-health",
    "https://example.invalid:bad/health", "https://example.invalid/health\\other",
    "https://bad host/health", "https://example.invalid/health\n" + CANARY,
])
def test_invalid_targets_are_not_echoed_or_requested(url):
    result = run_cli(url)
    assert result.returncode == 3
    assert json.loads(result.stdout) == {"event": "health_probe", "result": "misconfigured"}
    assert CANARY not in result.stdout + result.stderr
    assert result.stderr == ""


def test_http_is_disabled_without_explicit_loopback_flag(server):
    Handler.payload = payload()
    result = run_cli(server, allow=False)
    assert result.returncode == 3
    assert Handler.visits == []


def test_unreachable_target_returns_sanitized_unavailable(server):
    # Reserve then close a loopback port, without sending anything off-host.
    import socket
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    result = run_cli(f"http://127.0.0.1:{port}/health")
    assert result.returncode == 1
    assert result.stderr == "" and str(port) not in result.stdout


def test_synthetic_https_checks_trust_and_hostname(tmp_path):
    """Local synthetic cert only: no real domain, provider, or deployment."""
    import shutil
    import ssl

    if shutil.which("openssl") is None:
        pytest.skip("openssl CLI required for disposable HTTPS fixture")
    key, cert = tmp_path / "key.pem", tmp_path / "cert.pem"
    subprocess.run([
        "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
        "-keyout", str(key), "-out", str(cert), "-subj", "/CN=localhost",
        "-addext", "subjectAltName=DNS:localhost",
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    Handler.code, Handler.payload, Handler.content_type, Handler.visits = 200, payload(), "application/json", []
    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert, key)
    http.socket = tls.wrap_socket(http.socket, server_side=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        local_url = f"https://localhost:{http.server_port}/health"
        ip_url = f"https://127.0.0.1:{http.server_port}/health"
        # An untrusted self-signed certificate must not pass.
        assert run_cli(local_url, allow=False).returncode == 1
        trust = {"SSL_CERT_FILE": str(cert)}
        assert run_cli(local_url, allow=False, extra_env=trust).returncode == 0
        # Trusting the certificate is not enough when its name does not match.
        assert run_cli(ip_url, allow=False, extra_env=trust).returncode == 1
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=3)
