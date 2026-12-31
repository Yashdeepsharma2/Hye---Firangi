"""Surface synthetic, test-only failures when runner logs are inaccessible.

Only dedicated disposable MongoDB test modules are reported. Their fixtures
contain no real accounts or credentials; this is not a general log exporter.
"""
import re
import sys
from xml.etree import ElementTree


def emit(text: str) -> None:
    safe = re.sub(r"[\x00-\x1f\x7f]", " ", text)[:1000].replace("%", "%25")
    print(f"::error title=Disposable MongoDB test::{safe}")


def main(path: str) -> None:
    root = ElementTree.parse(path).getroot()
    for case in root.iter("testcase"):
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        if failure is None:
            continue
        emit("Test failed: " + case.get("classname", "unknown") + "." + case.get("name", "unknown"))
        if case.get("classname", "").split(".")[-1] not in {
            "test_live_database_additional", "test_live_cleanup_concurrency",
        }:
            continue
        for line in (failure.text or "").splitlines():
            line = line.strip()
            if line.startswith("E   "):
                emit(line)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected a JUnit XML report")
    main(sys.argv[1])
