#!/usr/bin/env python3
"""Inspect debug APK JNI ELF headers; no execution, release, or device-support claims."""
import struct
import sys
import zipfile
from pathlib import Path

# ABI: (ELF class: 1=32-bit, 2=64-bit, e_machine)
EXPECTED = {"armeabi-v7a": (1, 40), "arm64-v8a": (2, 183), "x86": (1, 3), "x86_64": (2, 62)}


def inspect(apk: Path) -> None:
    with zipfile.ZipFile(apk) as archive:
        entries = [entry for entry in archive.infolist()
                   if entry.filename.startswith("lib/") and entry.filename.endswith("/libfirangi_guard.so")]
        names = [entry.filename for entry in entries]
        expected_names = {f"lib/{abi}/libfirangi_guard.so" for abi in EXPECTED}
        if len(names) != len(expected_names) or set(names) != expected_names:
            raise ValueError("Unexpected or duplicate JNI ABI entries")
        for entry in entries:
            abi = entry.filename.split("/")[1]
            with archive.open(entry) as stream:
                header = stream.read(20)
            if len(header) < 20 or header[:4] != b"\x7fELF" or header[5] != 1:
                raise ValueError(f"Invalid little-endian ELF header: {abi}")
            machine = struct.unpack_from("<H", header, 18)[0]
            if (header[4], machine) != EXPECTED[abi]:
                raise ValueError(f"Unexpected ELF class or machine: {abi}")
    print("::notice title=Debug JNI ABI inventory::Four expected ABI ELF headers present; not a release or device support test")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected debug APK path")
    try:
        inspect(Path(sys.argv[1]))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Debug ABI inventory failed: {exc}") from None
