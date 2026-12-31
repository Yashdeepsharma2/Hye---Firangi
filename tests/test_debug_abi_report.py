"""Synthetic APK structure tests only, not an Android build or hardware test."""
import importlib.util
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "android-app/tools/inspect_debug_abis.py"
spec = importlib.util.spec_from_file_location("inspect_debug_abis", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def elf(klass, machine):
    header = bytearray(20)
    header[:4] = b"\x7fELF"
    header[4], header[5] = klass, 1
    struct.pack_into("<H", header, 18, machine)
    return bytes(header)


class DebugAbiReportTest(unittest.TestCase):
    def archive(self, variants):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "debug.apk"
        with zipfile.ZipFile(path, "w") as output:
            for abi, value in variants.items():
                output.writestr(f"lib/{abi}/libfirangi_guard.so", elf(*value))
        return path

    def test_expected_headers_are_accepted(self):
        module.inspect(self.archive(module.EXPECTED))

    def test_missing_and_wrong_architecture_are_rejected(self):
        missing = dict(module.EXPECTED)
        missing.pop("x86")
        with self.assertRaises(ValueError): module.inspect(self.archive(missing))
        wrong = dict(module.EXPECTED)
        wrong["x86_64"] = (2, 183)
        with self.assertRaises(ValueError): module.inspect(self.archive(wrong))


if __name__ == "__main__": unittest.main()
