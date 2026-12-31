"""Synthetic inspection fixtures; no release credentials or real APKs."""
import hashlib
import importlib.util
import json
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "android-app/tools"
sys.path.insert(0, str(TOOLS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


release = load("inspect_synthetic_release")
manifest = load("inspect_synthetic_manifest")


class SyntheticReleaseInspectionTests(unittest.TestCase):
    def test_apk_validation_checks_dex_r8_native_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            apk, mapping = root / "fixture.apk", root / "mapping.txt"
            data, cert = b"synthetic dex fixture nativeInspect nativeConfigurationVersion nativePublicLabel", "a" * 64
            digest = hashlib.sha256(b"classes.dex\0" + hashlib.sha256(data).digest()).hexdigest()
            mapping.write_text("com.firangi.agent.core.security.NativeGuard -> com.firangi.agent.core.security.NativeGuard:\n"
                               "    int nativeInspect(java.lang.String,java.lang.String) -> nativeInspect\n"
                               "com.firangi.agent.Example -> a.b:\n    void go() -> a\n")
            def make_apk(*, metadata=None, omit=None, symbol=release.SYMBOL):
                with zipfile.ZipFile(apk, "w") as archive:
                    archive.writestr("classes.dex", data)
                    archive.writestr("assets/integrity_expectations.json", json.dumps(metadata or {
                        "signer_sha256": cert, "dex_sha256": digest,
                        "official_url": "https://github.com/example/project/releases/download/v1/app.apk"}))
                    for abi, (elf_class, machine) in release.EXPECTED.items():
                        if abi == omit: continue
                        header = bytearray(20); header[:4] = b"\x7fELF"; header[4] = elf_class; header[5] = 1
                        struct.pack_into("<H", header, 18, machine)
                        archive.writestr(f"lib/{abi}/libfirangi_guard.so", header + symbol)
            make_apk()
            release.inspect(apk, cert, digest, mapping)
            for kwargs in ({"omit": "x86"}, {"symbol": b"wrong"}, {"metadata": {"secret": "not-a-real-secret"}}):
                make_apk(**kwargs)
                with self.assertRaises(ValueError): release.inspect(apk, cert, digest, mapping)
            make_apk()
            with self.assertRaises(ValueError): release.inspect(apk, cert, "b" * 64, mapping)
            mapping.write_text("com.firangi.agent.Example -> a.b:\n")
            with self.assertRaises(ValueError): release.inspect(apk, cert, digest, mapping)

    def test_manifest_checks_release_boundaries_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "AndroidManifest.xml"
            tree = ET.parse(ROOT / "android-app/app/src/main/AndroidManifest.xml")
            root = tree.getroot(); root.set("package", "com.firangi.agent")
            tree.write(path, encoding="utf-8")
            manifest.inspect(path)
            application = root.find("application")
            application.set(manifest.ANDROID + "debuggable", "true"); tree.write(path, encoding="utf-8")
            with self.assertRaises(ValueError): manifest.inspect(path)
            application.set(manifest.ANDROID + "debuggable", "false")
            service = application.find("service")
            service.set(manifest.ANDROID + "permission", "incorrect"); tree.write(path, encoding="utf-8")
            with self.assertRaises(ValueError): manifest.inspect(path)

    def test_synthetic_workflow_has_no_secrets_upload_or_write_permissions(self):
        workflow = (ROOT / ".github/workflows/android-synthetic-release-check.yml").read_text()
        for required in ("workflow_dispatch:", "contents: read", "persist-credentials: false", "check_synthetic_release.sh"):
            self.assertIn(required, workflow)
        for forbidden in ("${{ secrets.", "contents: write", "id-token: write", "upload-artifact", "pull_request_target"):
            self.assertNotIn(forbidden, workflow)
        script = (TOOLS / "check_synthetic_release.sh").read_text()
        for required in ("keytool -genkeypair", "test-only.p12", "rm -rf \"$SYNTHETIC_WORK\"",
                         "validateReleaseNetworkConfig", "validateReleaseIntegrity", "assembleProdRelease",
                         "inspect_synthetic_release.py", "inspect_synthetic_manifest.py", "apksigner\" verify"):
            self.assertIn(required, script)


if __name__ == "__main__":
    unittest.main()
