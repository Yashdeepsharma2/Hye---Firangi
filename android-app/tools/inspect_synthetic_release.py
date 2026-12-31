#!/usr/bin/env python3
"""Inspect a throwaway CI APK: this is not authenticity or production validation."""
import re
import struct
import sys
import zipfile
from pathlib import Path

from apk_evidence import calculate

EXPECTED = {"armeabi-v7a": (1, 40), "arm64-v8a": (2, 183), "x86": (1, 3), "x86_64": (2, 62)}
SYMBOL = b"Java_com_firangi_agent_core_security_NativeGuard_nativeInspect"


def inspect(apk: Path, cert: str, dex: str, mapping: Path) -> None:
    import json
    if not re.fullmatch(r"[0-9a-f]{64}", cert) or not re.fullmatch(r"[0-9a-f]{64}", dex):
        raise ValueError("Invalid synthetic digest")
    if calculate(apk)["dex_sha256"] != dex:
        raise ValueError("Synthetic DEX changed between passes")
    text = mapping.read_text(encoding="utf-8")
    lines = text.splitlines()
    header = "com.firangi.agent.core.security.NativeGuard -> com.firangi.agent.core.security.NativeGuard:"
    if header not in lines:
        raise ValueError("JNI class name was not retained")
    if not any((match := re.match(r"^(com\.firangi\.agent\.[^ ]+) -> ([^ ]+):$", line)) and
               match.group(1) != match.group(2) for line in lines):
        raise ValueError("No obfuscated application class found")
    with zipfile.ZipFile(apk) as archive:
        names = [entry.filename for entry in archive.infolist()]
        # R8 may omit unchanged members from its mapping. Inspecting DEX strings
        # checks their presence only; runtime linkage is checked by emulator boot.
        dex_entries = [info for info in archive.infolist() if re.fullmatch(r"classes(?:[2-9]|[1-9][0-9]+)?\.dex", info.filename)]
        # Only nativeInspect is reachable in release; R8 may remove the two
        # diagnostic-only native methods used by debug tests.
        native_names = (b"nativeInspect",)
        found = set()
        for entry in dex_entries:
            if entry.file_size > 100 * 1024 * 1024:
                raise ValueError("DEX too large")
            content = archive.read(entry)
            found.update(name for name in native_names if name in content)
        if found != set(native_names):
            raise ValueError("JNI method strings missing from DEX")
        path = "assets/integrity_expectations.json"
        if names.count(path) != 1:
            raise ValueError("Invalid integrity asset count")
        asset = archive.getinfo(path)
        if asset.file_size > 4096:
            raise ValueError("Integrity asset too large")
        metadata = json.loads(archive.read(asset))
        if metadata != {"signer_sha256": cert, "dex_sha256": dex,
                        "official_url": "https://github.com/example/project/releases/download/v1/app.apk"}:
            raise ValueError("Unexpected synthetic integrity metadata")
        expected = {f"lib/{abi}/libfirangi_guard.so" for abi in EXPECTED}
        actual = [name for name in names if name.startswith("lib/") and name.endswith("/libfirangi_guard.so")]
        if len(actual) != 4 or set(actual) != expected:
            raise ValueError("Unexpected JNI library set")
        for name in actual:
            abi = name.split("/")[1]
            info = archive.getinfo(name)
            if info.file_size > 20 * 1024 * 1024:
                raise ValueError("JNI library too large")
            content = archive.read(info)
            if len(content) < 20 or content[:4] != b"\x7fELF" or content[5] != 1:
                raise ValueError("Invalid native ELF")
            if (content[4], struct.unpack_from("<H", content, 18)[0]) != EXPECTED[abi] or SYMBOL not in content:
                raise ValueError("Native ABI or JNI symbol mismatch")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit("Expected APK, synthetic certificate digest, DEX digest and R8 mapping")
    try:
        inspect(Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    except ValueError as exc:
        print("::error title=Synthetic APK inspection::" + str(exc)[:200].replace("%", "%25"))
        raise SystemExit(1) from None
    except (OSError, zipfile.BadZipFile):
        raise SystemExit("Synthetic APK inspection failed") from None
    print("::notice title=Synthetic APK::DEX/asset consistency, R8 obfuscation, JNI names and four ELF headers checked; no authenticity claim")
