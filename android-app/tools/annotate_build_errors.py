#!/usr/bin/env python3
"""Expose selected build diagnostics as Actions annotations without copying the full log."""
import re
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(errors="replace").splitlines()
# Deliberate allowlist: compiler locations and ordinary Gradle failure headings.
patterns = (
    re.compile(r"^e: (?:file:|/).+"),
    re.compile(r"^\* What went wrong:$"),
    re.compile(r"^Execution failed for task '.+'\.$"),
    re.compile(r"^> (?:Compilation error|A failure occurred|Could not resolve|Could not find|No matching|SDK location|Process ).+"),
    re.compile(r"^FAILURE: Build failed with an exception\.$"),
)
selected = [line for line in lines if any(p.match(line) for p in patterns)]
for line in selected[:30]:
    # Prevent control characters and Actions workflow-command injection.
    line = re.sub(r"[\x00-\x1f\x7f]", " ", line)[:500]
    line = line.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::error title=Android build diagnostic::{line}")
if not selected:
    print("::error title=Android build diagnostic::Build failed; no allowlisted diagnostic was found. Review the Actions job log.")
