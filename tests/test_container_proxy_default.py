"""Protect the explicit safe Uvicorn default in the development container."""
import unittest
from pathlib import Path


class ContainerProxyDefaultTest(unittest.TestCase):
    def test_build_context_uses_allowlist_and_real_docker_smoke(self):
        root = Path(__file__).resolve().parents[1]
        rules = (root / "backend-api/.dockerignore").read_text().splitlines()
        self.assertIn("**", rules)
        self.assertIn("!requirements.txt", rules)
        self.assertIn("!app/**", rules)
        self.assertIn("**/.env.*", rules)
        self.assertIn("**/*.pem", rules)
        workflow = (root / ".github/workflows/backend-ci.yml").read_text()
        self.assertIn("bash backend-api/tools/ci_docker_context.sh", workflow)
        context_test = (root / "backend-api/tools/ci_docker_context.sh").read_text()
        self.assertIn("docker build", context_test)
        self.assertIn("COPY . /context/", context_test)

    def test_container_does_not_implicitly_trust_forwarded_headers(self):
        dockerfile = (Path(__file__).resolve().parents[1] / "backend-api" / "Dockerfile").read_text()
        command = next(line for line in dockerfile.splitlines() if line.startswith("CMD "))
        self.assertIn("--no-proxy-headers", command)
        self.assertNotIn("--forwarded-allow-ips", command)
