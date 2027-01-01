#!/usr/bin/env python3
"""Fail a targeted disposable-emulator run if required cases did not pass."""
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

REQUIRED = {
    "com.firangi.agent.ui.permissions.OverlayResumeTest": 1,
    "com.firangi.agent.ui.permissions.NotificationPermissionRefreshTest": 1,
    "com.firangi.agent.ui.permissions.FeatureChannelsTest": 1,
    "com.firangi.agent.ui.permissions.PermissionAccessibilityTest": 1,
    "com.firangi.agent.ui.permissions.PermissionDisclosureTest": 1,
}


def main(directory: str) -> None:
    cases = []
    for report in Path(directory).rglob("TEST-*.xml"):
        cases.extend(ElementTree.parse(report).getroot().iter("testcase"))
    counts = Counter(case.get("classname", "") for case in cases)
    identities = [(case.get("classname"), case.get("name")) for case in cases]
    failed = [case for case in cases if any(case.find(tag) is not None for tag in ("failure", "error", "skipped"))]
    missing = [name for name, minimum in REQUIRED.items() if counts[name] < minimum]
    if not cases or failed or missing or len(identities) != len(set(identities)):
        for case in failed:
            print("::error title=Permission matrix::Failed or skipped: " + str(case.get("classname")) + "." + str(case.get("name")))
            detail = case.find("failure")
            if detail is None:
                detail = case.find("error")
            if detail is not None:
                lines = (detail.text or "").splitlines()
                relevant = [line for line in lines if "com.firangi.agent" in line][:2]
                for line in lines[:3] + relevant:
                    clean = "".join(char if 32 <= ord(char) < 127 else " " for char in line)[:600].replace("%", "%25")
                    print("::error title=Permission matrix::" + clean)
        for name in missing:
            print("::error title=Permission matrix::Missing required test: " + name)
        if len(identities) != len(set(identities)):
            print("::error title=Permission matrix::Duplicate test identities")
        raise SystemExit(1)
    print(f"::notice title=Permission matrix::Required synthetic cases passed: {len(cases)}, no skips")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected instrumentation result directory")
    main(sys.argv[1])
