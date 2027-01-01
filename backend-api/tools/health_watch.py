#!/usr/bin/env python3
"""Optional one-process health watcher with a generic HTTPS webhook.

Opt-in operator configuration only; not started by the API. Emits fixed labels,
never target URLs, auth tokens, response bodies or exception messages.
"""
import argparse
import ipaddress
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from health_probe import NoRedirect, RESULT_CODES, probe, validate_target

WEBHOOK_TIMEOUT_SECONDS = 5
ALERT_STATES = frozenset({"healthy", "unavailable", "maintenance"})


def validate_webhook(value: str, *, allow_loopback_http: bool = False) -> str:
    if (not isinstance(value, str) or not value or len(value) > 2048
            or any(ord(c) < 33 or ord(c) > 126 for c in value)
            or any(c in value for c in ("?", "#", "\\"))):
        raise ValueError("Invalid webhook")
    try:
        parsed = urllib.parse.urlsplit(value)
        host, port = parsed.hostname, parsed.port
        if (not host or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment
                or (port is not None and not 1 <= port <= 65535)
                or not re.fullmatch(r"/[A-Za-z0-9/_.~\-]*", parsed.path)):
            raise ValueError("Invalid webhook")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
            if (len(host) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                                           for label in host.lower().split("."))):
                raise ValueError("Invalid webhook")
        if parsed.scheme == "https":
            return value
        if (parsed.scheme == "http" and allow_loopback_http
                and address is not None and address.is_loopback):
            return value
    except (TypeError, ValueError):
        pass
    raise ValueError("Invalid webhook")


def validate_token(value: str) -> str:
    # Empty is allowed for a protected, capability-based endpoint; otherwise
    # restrict header contents and never print them.
    if (not isinstance(value, str) or len(value) > 1024
            or any(ord(char) < 33 or ord(char) > 126 for char in value)):
        raise ValueError("Invalid token")
    return value


def deliver(webhook: str, token: str, state: str, *, allow_loopback_http: bool = False) -> str:
    """Attempt once. 2xx means endpoint acceptance, not on-call delivery.

    Non-2xx responses or failures can be ambiguous; do not retry here.
    """
    if state not in ALERT_STATES:
        raise ValueError("Invalid state")
    target = validate_webhook(webhook, allow_loopback_http=allow_loopback_http)
    token = validate_token(token)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps({"event": "firangi_health_status", "state": state},
                      separators=(",", ":")).encode("utf-8")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(urllib.request.Request(target, method="POST", data=body, headers=headers),
                         timeout=WEBHOOK_TIMEOUT_SECONDS) as response:
            return "accepted" if 200 <= response.status < 300 else "unknown"
    except urllib.error.HTTPError as error:
        # Explicit 4xx indicates a rejection by this endpoint. A 3xx or 5xx can
        # still be ambiguous; no redirect or automatic retry is attempted.
        try:
            return "rejected" if 400 <= error.code < 500 else "unknown"
        finally:
            error.close()
    except Exception:
        return "unknown"


class StateTracker:
    """Consecutive-sample thresholds only; in-memory, one process, no lock."""
    def __init__(self):
        self.state = "unknown"
        self.previous_sample = None
        self.count = 0

    def observe(self, sample: str) -> str | None:
        if sample not in ALERT_STATES:
            raise ValueError("Invalid sample")
        if sample == self.previous_sample:
            self.count = min(self.count + 1, 3)
        else:
            self.previous_sample, self.count = sample, 1
        threshold = {"healthy": 2, "unavailable": 3, "maintenance": 1}[sample]
        if self.count < threshold or sample == self.state:
            return None
        previous, self.state = self.state, sample
        # Initial healthy observations establish a baseline, not a recovery.
        return None if previous == "unknown" and sample == "healthy" else sample


def emit(state: str, delivery: str) -> None:
    print(json.dumps({"event": "health_watch", "state": state, "delivery": delivery},
                     separators=(",", ":")), flush=True)


def monitor(probe_once, deliver_once, *, interval: int, once: bool = False,
            max_samples: int | None = None, sleeper=time.sleep) -> int:
    """Run watcher; injectable limits exist for local tests, not persistent state."""
    tracker = StateTracker()
    samples = 0
    while True:
        sample = probe_once()
        if sample not in ALERT_STATES:
            emit("misconfigured", "not_attempted")
            return 3
        samples += 1
        transition = (sample if sample != "healthy" else None) if once else tracker.observe(sample)
        if transition is not None:
            outcome = deliver_once(transition)
            if outcome not in {"accepted", "rejected", "unknown"}:
                raise ValueError("Invalid delivery result")
            emit(transition, outcome)
            # No silent retry after an uncertain outcome; an external supervisor
            # must observe the checker itself and handle alert-delivery failure.
            if outcome != "accepted":
                return 4
        elif once:
            emit(sample, "not_attempted")
        if once:
            return RESULT_CODES[sample]
        if max_samples is not None and samples >= max_samples:
            return 0
        sleeper(interval)


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # Do not echo accidental secrets in unrecognized arguments.
        self.exit(3, "Invalid arguments\n")


def interval_seconds(value: str) -> int:
    try:
        result = int(value)
        if 10 <= result <= 3600:
            return result
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("Invalid interval")


def main() -> int:
    parser = SafeArgumentParser(description="Optional health watcher with generic webhook")
    parser.add_argument("--once", action="store_true", help="Check once; not a persistent monitor")
    parser.add_argument("--interval", type=interval_seconds, default=30,
                        metavar="SECONDS", help="Interval in seconds (10 to 3600)")
    parser.add_argument("--allow-loopback-http", action="store_true",
                        help="Permit literal loopback HTTP for disposable tests only")
    args = parser.parse_args()
    try:
        health_url = validate_target(os.environ.get("FIRANGI_HEALTH_URL", ""),
                                     allow_loopback_http=args.allow_loopback_http)
        webhook = validate_webhook(os.environ.get("FIRANGI_ALERT_URL", ""),
                                   allow_loopback_http=args.allow_loopback_http)
        token = validate_token(os.environ.get("FIRANGI_ALERT_BEARER", ""))
    except ValueError:
        emit("misconfigured", "not_attempted")
        return 3
    try:
        return monitor(
            lambda: probe(health_url, allow_loopback_http=args.allow_loopback_http),
            lambda state: deliver(webhook, token, state, allow_loopback_http=args.allow_loopback_http),
            interval=args.interval, once=args.once,
        )
    except KeyboardInterrupt:
        return 0
    except Exception:
        emit("error", "not_attempted")
        return 4


if __name__ == "__main__":
    sys.exit(main())
