#!/usr/bin/env python3
"""Show synthetic emulator boot diagnostics when Actions log archives are unavailable."""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
lines = path.read_text(errors="replace").splitlines() if path.exists() else []
for line in lines[-25:] or ["No emulator startup output"]:
    safe = re.sub(r"[\x00-\x1f\x7f]", " ", line)[:600].replace("%", "%25")
    print(f"::error title=Emulator boot::{safe}")
