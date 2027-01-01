"""Opt-in watcher tests using only synthetic loopback webhooks and TLS."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("health_watch", TOOLS / "health_watch.py")
watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watch)
TOKEN = "synthetic-secret-token"
PATH_CANARY = "synthetic-private-webhook-path"


class Handler(BaseHTTPRequestHandler):
    health_status = "unavailable"
    webhook_status = 204
    received = []
    visits = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.__class__.visits.append(self.path)
        if self.path != "/health":
            self.send_error(404)
            return
        state = self.health_status
        if state == "unavailable":
            self.send_error(503)
            return
        data = json.dumps({"status": "ok" if state == "healthy" else "maintenance",
                           "maintenance": state == "maintenance", "uptime_seconds": 1,
                           "min_required_version": None}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.__class__.visits.append(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.__class__.received.append((self.path, self.headers.get("Authorization"), body))
        if self.webhook_status == "disconnect":
            self.connection.shutdown(socket.SHUT_RDWR)
            self.connection.close()
            return
        self.send_response(self.webhook_status)
        if self.webhook_status == 302:
            self.send_header("Location", "/redirect-target")
        self.send_header("Content-Length", "0")
        self.end_headers()


@pytest.fixture
def server():
    Handler.health_status, Handler.webhook_status, Handler.received, Handler.visits = "unavailable", 204, [], []
    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{http.server_port}"
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=3)


def run_cli(base, *, health=None, alert=None, token=TOKEN, loopback=True, env_extra=None):
    env = os.environ.copy()
    env.pop("SSL_CERT_FILE", None)
    env.pop("SSL_CERT_DIR", None)
    env.update({"FIRANGI_HEALTH_URL": health if health is not None else base + "/health",
                "FIRANGI_ALERT_URL": alert if alert is not None else base + "/" + PATH_CANARY,
                "FIRANGI_ALERT_BEARER": token,
                "HTTP_PROXY": "http://127.0.0.1:1", "HTTPS_PROXY": "http://127.0.0.1:1"})
    if env_extra:
        env.update(env_extra)
    command = [sys.executable, str(TOOLS / "health_watch.py"), "--once"]
    if loopback:
        command.append("--allow-loopback-http")
    return subprocess.run(command, env=env, text=True, capture_output=True, timeout=12)


def assert_safe(result, expected_state, expected_delivery, exit_code):
    assert result.returncode == exit_code
    assert json.loads(result.stdout) == {"event": "health_watch", "state": expected_state,
                                         "delivery": expected_delivery}
    assert result.stderr == ""
    assert TOKEN not in result.stdout and PATH_CANARY not in result.stdout


@pytest.mark.parametrize("state,exit_code", [("unavailable", 1), ("maintenance", 2)])
def test_actual_http_alert_contains_only_fixed_state(server, state, exit_code):
    Handler.health_status = state
    result = run_cli(server)
    assert_safe(result, state, "accepted", exit_code)
    assert len(Handler.received) == 1
    path, auth, body = Handler.received[0]
    assert path == "/" + PATH_CANARY and auth == "Bearer " + TOKEN
    assert json.loads(body) == {"event": "firangi_health_status", "state": state}
    assert TOKEN.encode() not in body and PATH_CANARY.encode() not in body


def test_healthy_one_shot_never_alerts(server):
    Handler.health_status = "healthy"
    assert_safe(run_cli(server), "healthy", "not_attempted", 0)
    assert Handler.received == []


@pytest.mark.parametrize("status,outcome", [(429, "rejected"), (503, "unknown"),
                                             (302, "unknown"), ("disconnect", "unknown")])
def test_failed_or_ambiguous_delivery_does_not_retry_or_follow_redirect(server, status, outcome):
    Handler.webhook_status = status
    assert_safe(run_cli(server), "unavailable", outcome, 4)
    assert len(Handler.received) == 1
    assert "/redirect-target" not in Handler.visits


@pytest.mark.parametrize("alert,token", [
    ("http://example.invalid/alert", TOKEN),
    ("https://name:password@example.invalid/alert", TOKEN),
    ("https://example.invalid/alert?secret=" + PATH_CANARY, TOKEN),
    ("https://example.invalid/alert#" + PATH_CANARY, TOKEN),
    ("https://example.invalid:bad/alert", TOKEN),
    ("https://example.invalid/alert", TOKEN + "\r\ninjected"),
])
def test_invalid_configuration_never_contacts_server_or_echoes_secret(server, alert, token):
    assert_safe(run_cli(server, alert=alert, token=token), "misconfigured", "not_attempted", 3)
    assert Handler.visits == [] and Handler.received == []


def test_argument_errors_do_not_echo_accidental_secret():
    result = subprocess.run([sys.executable, str(TOOLS / "health_watch.py"), "--interval", TOKEN],
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 3
    assert TOKEN not in result.stdout + result.stderr
    assert result.stderr == "Invalid arguments\n"


def test_plain_http_requires_explicit_literal_loopback_override(server):
    assert_safe(run_cli(server, loopback=False), "misconfigured", "not_attempted", 3)
    assert Handler.visits == []


def test_transition_thresholds_recovery_and_planned_maintenance():
    tracker = watch.StateTracker()
    samples = ["healthy", "healthy", "unavailable", "healthy", "unavailable", "unavailable",
               "unavailable", "unavailable", "healthy", "healthy", "maintenance", "maintenance", "healthy", "healthy"]
    assert [tracker.observe(sample) for sample in samples] == [
        None, None, None, None, None, None, "unavailable", None, None, "healthy", "maintenance", None, None, "healthy"]
    with pytest.raises(ValueError):
        tracker.observe("bad")


def test_monitor_emits_transitions_once_and_stops_on_delivery_error(capsys):
    samples = iter(["healthy", "healthy", "unavailable", "unavailable", "unavailable", "healthy", "healthy"])
    sent, sleeps = [], []
    def send(state):
        sent.append(state)
        return "accepted" if state == "unavailable" else "unknown"
    result = watch.monitor(lambda: next(samples), send, interval=10, max_samples=7, sleeper=sleeps.append)
    assert result == 4 and sent == ["unavailable", "healthy"]
    assert sleeps == [10] * 6
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert lines == [{"event": "health_watch", "state": "unavailable", "delivery": "accepted"},
                     {"event": "health_watch", "state": "healthy", "delivery": "unknown"}]


def test_multiple_real_http_samples_emit_outage_and_recovery(server, capsys):
    # Real loopback probe and webhook, but injectable sleep avoids waiting 40s.
    sequence = iter(["unavailable", "unavailable", "unavailable", "healthy", "healthy"])
    def read_health():
        Handler.health_status = next(sequence)
        return watch.probe(server + "/health", allow_loopback_http=True)
    def send(state):
        return watch.deliver(server + "/" + PATH_CANARY, TOKEN, state, allow_loopback_http=True)
    assert watch.monitor(read_health, send, interval=10, max_samples=5, sleeper=lambda _: None) == 0
    assert [json.loads(body)["state"] for _, _, body in Handler.received] == ["unavailable", "healthy"]
    assert all(auth == "Bearer " + TOKEN for _, auth, _ in Handler.received)
    assert [json.loads(line)["state"] for line in capsys.readouterr().out.splitlines()] == ["unavailable", "healthy"]


def test_https_webhook_verifies_certificate_and_hostname(tmp_path):
    if shutil.which("openssl") is None:
        pytest.skip("openssl CLI required for disposable HTTPS fixture")
    key, cert = tmp_path / "key.pem", tmp_path / "cert.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-keyout", str(key), "-out", str(cert), "-subj", "/CN=localhost",
                    "-addext", "subjectAltName=DNS:localhost"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    Handler.health_status, Handler.webhook_status, Handler.received, Handler.visits = "unavailable", 204, [], []
    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert, key)
    http.socket = tls.wrap_socket(http.socket, server_side=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        host = f"https://localhost:{http.server_port}"
        ip = f"https://127.0.0.1:{http.server_port}"
        # Untrusted alert connection fails; no insecure TLS fallback is used.
        result = run_cli(host, loopback=False)
        assert_safe(result, "unavailable", "unknown", 4)
        assert Handler.received == []
        trusted = {"SSL_CERT_FILE": str(cert)}
        result = run_cli(host, loopback=False, env_extra=trusted)
        assert_safe(result, "unavailable", "accepted", 1)
        assert len(Handler.received) == 1
        Handler.received.clear()
        result = run_cli(ip, loopback=False, env_extra=trusted)
        assert_safe(result, "unavailable", "unknown", 4)
        assert Handler.received == []
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=3)
