#!/usr/bin/env python3
"""One-shot, opt-in HTTP health probe. Not a scheduler or alert delivery system.

The target is operator-supplied configuration, never user input. Output consists
only of fixed status labels; it does not include a target, body or exception.
"""
import argparse
import ipaddress
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

MAX_RESPONSE_BYTES = 4096
TIMEOUT_SECONDS = 5
RESULT_CODES = {"healthy": 0, "unavailable": 1, "maintenance": 2, "misconfigured": 3}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_target(value: str, *, allow_loopback_http: bool = False) -> str:
    if (not isinstance(value, str) or not value or len(value) > 2048
            or any(ord(c) < 33 or ord(c) > 126 for c in value)
            or any(c in value for c in ("?", "#", "\\"))):
        raise ValueError("Invalid target")
    try:
        parts = urllib.parse.urlsplit(value)
        host, port = parts.hostname, parts.port
        if (parts.username is not None or parts.password is not None or not host
                or parts.path != "/health" or parts.query or parts.fragment
                or (port is not None and not 1 <= port <= 65535)):
            raise ValueError("Invalid target")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
            if (len(host) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                                           for label in host.lower().split("."))):
                raise ValueError("Invalid target")
        if parts.scheme == "https":
            return value
        if (parts.scheme == "http" and allow_loopback_http and address is not None
                and address.is_loopback):
            return value
    except (ValueError, TypeError):
        pass
    raise ValueError("Invalid target")


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field")
        result[key] = value
    return result


def _invalid_number(value):
    raise ValueError("Invalid numeric value")


def probe(value: str, *, allow_loopback_http: bool = False) -> str:
    try:
        target = validate_target(value, allow_loopback_http=allow_loopback_http)
    except ValueError:
        return "misconfigured"
    # Ignore ambient proxy variables, cookies and redirects. The default SSL
    # context performs normal certificate/hostname verification for HTTPS.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(urllib.request.Request(target, method="GET", headers={"Accept": "application/json"}),
                         timeout=TIMEOUT_SECONDS) as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                return "unavailable"
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(payload) > MAX_RESPONSE_BYTES:
                return "unavailable"
        data = json.loads(payload, object_pairs_hook=_unique_fields, parse_constant=_invalid_number)
        if (not isinstance(data, dict)
                or not {"status", "maintenance", "uptime_seconds", "min_required_version"} <= data.keys()
                or type(data.get("maintenance")) is not bool
                or type(data.get("uptime_seconds")) is not int or data["uptime_seconds"] < 0
                or not (data.get("min_required_version") is None
                        or (type(data["min_required_version"]) is int and data["min_required_version"] >= 0))):
            return "unavailable"
        if data.get("status") == "ok" and data["maintenance"] is False:
            return "healthy"
        if data.get("status") == "maintenance" and data["maintenance"] is True:
            return "maintenance"
    except Exception:
        # Network, parsing and TLS errors are intentionally not logged. A local
        # timeout does not prove an already-issued server operation has stopped.
        pass
    return "unavailable"


def main() -> int:
    parser = argparse.ArgumentParser(description="One-shot bounded health probe")
    parser.add_argument("--allow-loopback-http", action="store_true",
                        help="Permit literal loopback HTTP only for disposable local tests")
    args = parser.parse_args()
    result = probe(os.environ.get("FIRANGI_HEALTH_URL", ""), allow_loopback_http=args.allow_loopback_http)
    print(json.dumps({"event": "health_probe", "result": result}, separators=(",", ":")))
    return RESULT_CODES[result]


if __name__ == "__main__":
    sys.exit(main())
