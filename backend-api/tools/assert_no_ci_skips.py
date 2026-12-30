"""Fail the replica CI job if any backend tests were silently skipped."""
import sys
from xml.etree import ElementTree


def main(path: str) -> None:
    root = ElementTree.parse(path).getroot()
    cases = list(root.iter("testcase"))
    if not cases:
        raise SystemExit("No test cases were recorded")
    skipped = sum(case.find("skipped") is not None for case in cases)
    if skipped:
        raise SystemExit(f"Replica job unexpectedly skipped {skipped} test(s)")
    print(f"Replica job recorded {len(cases)} tests and no skips")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected one JUnit XML path")
    main(sys.argv[1])
