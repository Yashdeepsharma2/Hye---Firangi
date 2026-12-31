#!/usr/bin/env python3
"""Report synthetic emulator test failures and reject empty/skipped test runs."""
import re
import sys
from pathlib import Path
from xml.etree import ElementTree


def annotation(message):
    message = re.sub(r"[\x00-\x1f\x7f]", " ", message)[:800].replace("%", "%25")
    print(f"::error title=Emulator instrumentation::{message}")


def main(directory):
    reports = list(Path(directory).rglob("TEST-*.xml"))
    cases = []
    for report in reports:
        cases.extend(ElementTree.parse(report).getroot().iter("testcase"))
    if not cases:
        annotation("No instrumentation test cases were reported")
        raise SystemExit(1)
    failed = []
    skipped = []
    for case in cases:
        name = (case.get("classname") or "") + "." + (case.get("name") or "")
        if case.find("skipped") is not None:
            skipped.append(name)
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        if failure is not None:
            failed.append(name)
            annotation("Failed: " + name)
            # Android test fixtures contain only synthetic inputs, not secrets.
            for line in (failure.text or "").splitlines()[:3]:
                annotation(line)
    for name in skipped:
        annotation("Skipped: " + name)
    if failed or skipped:
        raise SystemExit(1)
    print(f"Emulator reported {len(cases)} passing instrumentation tests with no skips")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected instrumentation report directory")
    main(sys.argv[1])
