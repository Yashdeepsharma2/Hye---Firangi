"""Inspect a local APK; outputs public digests only, not proof of authenticity."""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

MAX_DEX = 100 * 1024 * 1024
MAX_APK = 512 * 1024 * 1024
DEX_NAME = re.compile(r"classes(?:[2-9]|[1-9][0-9]+)?\.dex")


def calculate(path: Path) -> dict:
    if not 0 < path.stat().st_size <= MAX_APK:
        raise ValueError("APK size is invalid")
    apk = hashlib.sha256()
    with path.open("rb") as source:
        size = 0
        while chunk := source.read(8192):
            size += len(chunk)
            if size > MAX_APK:
                raise ValueError("APK too large")
            apk.update(chunk)
    aggregate = hashlib.sha256()
    with zipfile.ZipFile(path) as archive:
        names = [entry.filename for entry in archive.infolist()
                 if entry.filename.startswith("classes") and entry.filename.endswith(".dex")]
        if (not names or len(names) > 32 or len(set(names)) != len(names)
                or "classes.dex" not in names or any(not DEX_NAME.fullmatch(name) for name in names)):
            raise ValueError("Invalid DEX set")
        for name in sorted(names):
            digest = hashlib.sha256()
            size = 0
            with archive.open(name) as source:
                while chunk := source.read(8192):
                    size += len(chunk)
                    if size > MAX_DEX:
                        raise ValueError("DEX file too large")
                    digest.update(chunk)
            aggregate.update(name.encode("utf-8"))
            aggregate.update(b"\0")
            aggregate.update(digest.digest())
    return {"apk_sha256": apk.hexdigest(), "dex_sha256": aggregate.hexdigest(), "dex_count": len(names)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute local APK/DEX evidence, not an authenticity verdict")
    parser.add_argument("apk", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(calculate(args.apk), sort_keys=True))
    except (OSError, ValueError, zipfile.BadZipFile):
        parser.exit(1, "Unable to inspect APK.\n")


if __name__ == "__main__":
    main()
