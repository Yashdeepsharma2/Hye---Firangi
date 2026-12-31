"""Protect the explicit safe Uvicorn default in the development container."""
import unittest
from pathlib import Path


class ContainerProxyDefaultTest(unittest.TestCase):
    def test_container_does_not_implicitly_trust_forwarded_headers(self):
        dockerfile = (Path(__file__).resolve().parents[1] / "backend-api" / "Dockerfile").read_text()
        command = next(line for line in dockerfile.splitlines() if line.startswith("CMD "))
        self.assertIn("--no-proxy-headers", command)
        self.assertNotIn("--forwarded-allow-ips", command)
