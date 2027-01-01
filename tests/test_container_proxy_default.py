"""Protect the explicit safe Uvicorn default in the development container."""
import unittest
from pathlib import Path


class ContainerProxyDefaultTest(unittest.TestCase):
    def test_build_context_uses_allowlist_and_real_docker_smoke(self):
        root = Path(__file__).resolve().parents[1]
        rules = (root / "backend-api/.dockerignore").read_text().splitlines()
        self.assertIn("**", rules)
        self.assertIn("!requirements.txt", rules)
        self.assertIn("!app/*.py", rules)
        for package in ("core", "db", "models", "routes", "services"):
            self.assertIn(f"!app/{package}/", rules)
            self.assertIn(f"!app/{package}/*.py", rules)
        self.assertIn("**/.env.*", rules)
        self.assertIn("**/*.pem", rules)
        workflow = (root / ".github/workflows/backend-ci.yml").read_text()
        self.assertIn("bash backend-api/tools/ci_docker_context.sh", workflow)
        context_test = (root / "backend-api/tools/ci_docker_context.sh").read_text()
        self.assertIn("docker build", context_test)
        self.assertIn("COPY . /context/", context_test)

    def test_runtime_tree_requires_review_for_new_resources_and_packages(self):
        app = Path(__file__).resolve().parents[1] / "backend-api/app"
        packages = {"core", "db", "models", "routes", "services"}
        for path in app.rglob("*"):
            if any(part in {"__pycache__", ".pytest_cache"} for part in path.relative_to(app).parts):
                continue
            relative = path.relative_to(app)
            if path.is_dir():
                self.assertIn(str(relative), packages, f"Review Docker context for {relative}")
            elif path.is_file():
                self.assertTrue(path.suffix == ".py" and not path.name.startswith(".env"),
                                f"Review runtime resource: {relative}")
                self.assertTrue(len(relative.parts) == 1 or
                                (len(relative.parts) == 2 and relative.parts[0] in packages),
                                f"Review Docker context for {relative}")

    def test_container_does_not_implicitly_trust_forwarded_headers(self):
        dockerfile = (Path(__file__).resolve().parents[1] / "backend-api" / "Dockerfile").read_text()
        command = next(line for line in dockerfile.splitlines() if line.startswith("CMD "))
        self.assertIn("--no-proxy-headers", command)
        self.assertNotIn("--forwarded-allow-ips", command)
