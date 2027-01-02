"""Phase 01 scaffold checks; run with python3 -m unittest discover -s tests -v."""

import ast
import json
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DIRECTORIES = """
backend-api/app/core
backend-api/app/db
backend-api/app/models
backend-api/app/routes
backend-api/app/services
backend-api/tests
android-app/app/src/main/cpp
android-app/app/src/main/assets/wakeword
android-app/app/src/main/assets/sounds
android-app/app/src/main/assets/lottie
android-app/app/src/main/res/xml
android-app/app/src/main/res/values
android-app/app/src/main/res/values-hi
android-app/app/src/main/java/com/firangi/agent/di
android-app/app/src/main/java/com/firangi/agent/core/security
android-app/app/src/main/java/com/firangi/agent/core/storage
android-app/app/src/main/java/com/firangi/agent/core/network
android-app/app/src/main/java/com/firangi/agent/core/permissions
android-app/app/src/main/java/com/firangi/agent/data/model
android-app/app/src/main/java/com/firangi/agent/data/repository
android-app/app/src/main/java/com/firangi/agent/voice
android-app/app/src/main/java/com/firangi/agent/overlay
android-app/app/src/main/java/com/firangi/agent/automation
android-app/app/src/main/java/com/firangi/agent/ui/theme
android-app/app/src/main/java/com/firangi/agent/ui/navigation
android-app/app/src/main/java/com/firangi/agent/ui/security
android-app/app/src/main/java/com/firangi/agent/ui/splash
android-app/app/src/main/java/com/firangi/agent/ui/auth
android-app/app/src/main/java/com/firangi/agent/ui/home
android-app/app/src/main/java/com/firangi/agent/ui/chat
android-app/app/src/main/java/com/firangi/agent/ui/tasks
android-app/app/src/main/java/com/firangi/agent/ui/plans
android-app/app/src/main/java/com/firangi/agent/ui/permissions
android-app/app/src/main/java/com/firangi/agent/ui/settings
android-app/app/src/main/java/com/firangi/agent/ui/owner
android-app/app/src/main/java/com/firangi/agent/ui/legal
owner-admin-web/src/pages
docs
.github/workflows
""".split()

ROOT_FILES = """
README.md .env.example .gitignore docker-compose.yml
backend-api/requirements.txt backend-api/Dockerfile
backend-api/app/main.py backend-api/app/config.py
android-app/build.gradle.kts android-app/settings.gradle.kts
android-app/app/build.gradle.kts android-app/app/proguard-rules.pro
android-app/app/src/main/AndroidManifest.xml
android-app/app/src/main/java/com/firangi/agent/FirangiApp.kt
owner-admin-web/index.html owner-admin-web/package.json owner-admin-web/src/api.js
.github/workflows/backend-ci.yml .github/workflows/android-signed-release.yml
""".split()

BACKEND_FILES = {
    "core": "security integrity rate_limiter logger",
    "db": "mongo seed",
    "models": "user owner plan plan_order email_otp activation_code task_log tamper_event app_release",
    "routes": "health security_gate auth plans_billing agent_brain owner_admin ota_update support",
    "services": "brevo_smtp gemini_gateway action_schema quota_service license_service prompt_builder expiry_scheduler",
}


class Phase01StructureTests(unittest.TestCase):
    def test_requested_directories_exist(self):
        for directory in DIRECTORIES:
            with self.subTest(directory=directory):
                self.assertTrue((ROOT / directory).is_dir())

    def test_scaffold_files_exist(self):
        files = list(ROOT_FILES)
        for directory, names in BACKEND_FILES.items():
            files.extend(f"backend-api/app/{directory}/{name}.py" for name in names.split())
        files.extend(f"docs/{name}.md" for name in (
            "ARCHITECTURE_ZERO_COST", "MONGODB_COLLECTIONS", "BREVO_SMTP_TEMPLATES",
            "ANTI_MOD_SECURITY_CHECKLIST", "WAKEWORD_HEY_FIRANGI_GUIDE",
            "OEM_PERMISSION_GUIDE", "LAUNCH_CHECKLIST",
        ))
        files.extend(f"backend-api/tests/{name}.py" for name in (
            "test_email_auth_session", "test_brevo_plan_delivery", "test_apk_integrity",
            "test_owner_admin", "test_quota_gemini",
        ))
        files.extend(f"android-app/app/src/main/{name}" for name in (
            "cpp/CMakeLists.txt", "cpp/firangi_guard.cpp", "cpp/obf_strings.h",
            "res/xml/accessibility_service_config.xml", "res/xml/file_paths.xml",
            "res/xml/network_security_config.xml", "res/values/strings.xml",
            "res/values-hi/strings.xml",
        ))
        for file in files:
            with self.subTest(file=file):
                self.assertTrue((ROOT / file).is_file())

    def test_branding_and_package_configuration(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Firangi", readme)
        self.assertIn("Hey Firangi", readme)
        self.assertIn("com.firangi.agent", readme)
        strings = ET.parse(ROOT / "android-app/app/src/main/res/values/strings.xml")
        self.assertEqual(strings.find("string[@name='app_name']").text, "Firangi")
        self.assertIn("package com.firangi.agent", (ROOT / "android-app/app/src/main/java/com/firangi/agent/FirangiApp.kt").read_text())

    def test_example_environment_has_no_secrets(self):
        lines = (ROOT / ".env.example").read_text().splitlines()
        env = dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))
        self.assertEqual(env["APP_NAME"], "Firangi")
        self.assertEqual(env["EXPECTED_PKG_NAME"], "com.firangi.agent")
        self.assertTrue(env["MONGO_URI"].startswith("mongodb://127.0.0.1:"))
        for key in ("BREVO_SMTP_USER", "BREVO_SMTP_PASS", "BREVO_SENDER_EMAIL", "GEMINI_API_KEYS", "APP_SIGNING_SECRET", "EXPECTED_CERT_SHA256", "OWNER_EMAIL", "OWNER_INITIAL_PASSWORD"):
            with self.subTest(key=key):
                self.assertEqual(env[key], "")

    def test_secret_files_ignored_and_example_tracked(self):
        for path in (".env", ".env.production", "release.jks", "release.keystore", "local.properties"):
            with self.subTest(path=path):
                result = subprocess.run(["git", "check-ignore", "--no-index", "-q", path], cwd=ROOT, check=False)
                self.assertEqual(result.returncode, 0)
        result = subprocess.run(["git", "check-ignore", "--no-index", "-q", ".env.example"], cwd=ROOT, check=False)
        self.assertEqual(result.returncode, 1)

    def test_placeholder_source_syntax(self):
        for path in (ROOT / "backend-api").rglob("*.py"):
            with self.subTest(path=path):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for path in (ROOT / "android-app").rglob("*.xml"):
            with self.subTest(path=path):
                ET.parse(path)
        json.loads((ROOT / "owner-admin-web/package.json").read_text())

    def test_no_disallowed_integrations_or_identifiers_in_source(self):
        # Scope is application source and config, not explanatory documentation.
        # Supabase Auth is now explicitly requested by the owner; device identifiers remain prohibited.
        forbidden = ("imei", "android_id", "device_id")
        for directory in ("backend-api", "android-app", "owner-admin-web"):
            for path in (ROOT / directory).rglob("*"):
                if not path.is_file() or path.name == ".gitkeep" or "__pycache__" in path.parts:
                    continue
                # These are binary resources/tools, not source files to decode as UTF-8.
                if path.suffix.lower() in {".jar", ".webp", ".png", ".jpg", ".jpeg"}:
                    continue
                text = path.read_text(encoding="utf-8").lower()
                for term in forbidden:
                    with self.subTest(path=path, term=term):
                        self.assertNotIn(term, text)


if __name__ == "__main__":
    unittest.main()
