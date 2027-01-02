"""Static CI checks, not execution of GitHub Actions."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CIContractTests(unittest.TestCase):
    def test_backend_workflow_uses_unprivileged_pr_context_and_pinned_actions(self):
        workflow = (ROOT / ".github/workflows/backend-ci.yml").read_text()
        for fragment in ("  pull_request:", "  push:", "  workflow_dispatch:", "  contents: read",
                         "persist-credentials: false", "MONGO_TEST_URI: ''", "MONGO_REPLICA_TEST_URI: ''",
                         "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683",
                         "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
                         "python -m pytest -q backend-api/tests", "python -m unittest discover -s tests -q"):
            self.assertIn(fragment, workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertIn("uses: ./.github/workflows/android-manual-checks.yml", workflow)
        for forbidden in ("pull_request_target", "${{ secrets.", "id-token: write", "contents: write"):
            self.assertNotIn(forbidden, workflow)

    def test_replica_job_is_disposable_and_never_uses_credentials(self):
        workflow = (ROOT / ".github/workflows/backend-ci.yml").read_text()
        for fragment in ("  mongo-integration:", "127.0.0.1:27017:27017", '"$CI_MONGO_IMAGE" --replSet rs0',
                         "backend-api/tools/initialize_ci_replica.py", "backend-api/tools/assert_no_ci_skips.py",
                         "MONGO_TEST_URI: mongodb://127.0.0.1:27017/?replicaSet=rs0",
                         "MONGO_REPLICA_TEST_URI: mongodb://127.0.0.1:27017/?replicaSet=rs0",
                         "if: always()", "docker rm -f firangi-ci-mongo"):
            self.assertIn(fragment, workflow)
        script = (ROOT / "backend-api/tools/initialize_ci_replica.py").read_text()
        self.assertIn('"host": "127.0.0.1:27017"', script)
        self.assertNotIn('os.environ', script)

    def test_mongodb_references_are_pinned_and_used_by_jobs_and_compose(self):
        workflow = (ROOT / ".github/workflows/backend-ci.yml").read_text()
        compose = (ROOT / "docker-compose.yml").read_text()
        ci = "mongo:7.0.16@sha256:c630c59342c1493d50345136df2af14a76b9e827dd5316bfabee07a0880a5f3a"
        dev = "mongo:7@sha256:2e7d41a1f44c2298ee549ab9be485f1e09fc80864b39d55b2a738d7bd8651208"
        self.assertIn(f"CI_MONGO_IMAGE: {ci}", workflow)
        self.assertIn(f"DEV_MONGO_IMAGE: {dev}", workflow)
        self.assertIn(f"image: {dev}", compose)
        self.assertIn('"$CI_MONGO_IMAGE" --replSet rs0', workflow)
        self.assertIn('"$CI_MONGO_IMAGE" --replSet firangiFailover', workflow)
        self.assertIn('docker pull "$DEV_MONGO_IMAGE"', workflow)

    def test_ci_skip_check_rejects_empty_and_skipped_suites(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("ci_skip_check", ROOT / "backend-api/tools/assert_no_ci_skips.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "results.xml"
            for xml in ('<testsuites/>', '<testsuites><testsuite><testcase><skipped/></testcase></testsuite></testsuites>'):
                path.write_text(xml)
                with self.assertRaises(SystemExit): module.main(str(path))
            path.write_text('<testsuites><testsuite><testcase/></testsuite></testsuites>')
            module.main(str(path))

    def test_container_smoke_is_explicitly_manual_and_disposable(self):
        workflow = (ROOT / ".github/workflows/backend-ci.yml").read_text()
        container_job = workflow.split("  container-smoke:", 1)[1].split("  tests:", 1)[0]
        self.assertIn("github.event_name == 'workflow_dispatch'", container_job)
        self.assertIn("backend-api/tools/ci_container_smoke.sh", container_job)
        self.assertIn("backend-api/tools/ci_edge_proxy_smoke.sh", container_job)
        self.assertIn("docker compose -p firangici down -v", container_job)
        self.assertNotIn("${{ secrets.", container_job)
        script = (ROOT / "backend-api/tools/ci_container_smoke.sh").read_text()
        for fragment in ("docker compose -p firangici config --quiet", "docker build --tag",
                         "127.0.0.1:18000:8000", "10001:10001", '"Cache-Control"',
                         "docker compose -p firangici stop mongo"):
            self.assertIn(fragment, script)

    def test_android_debug_workflow_is_manual_and_non_publishing(self):
        workflow = (ROOT / ".github/workflows/android-manual-checks.yml").read_text()
        for fragment in ("  workflow_dispatch:", "  workflow_call:", "  contents: read", "persist-credentials: false",
                         "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683",
                         "JAVA_HOME_17_X64", "platforms;android-35", "cmake;3.22.1",
                         ":app:assembleDevDebug", ":app:assembleDevDebugAndroidTest", ":app:testDevDebugUnitTest",
                         "system-images;android-35;google_apis;x86_64", ":app:connectedDevDebugAndroidTest",
                         "report_instrumentation_results.py", "run_recognition_fake_checks.sh",
                         "run_local_command_fake_checks.sh", "run_voice_tools_host_checks.sh"):
            self.assertIn(fragment, workflow)
        for forbidden in ("  pull_request:", "  push:", "pull_request_target", "${{ secrets.",
                          "contents: write", "id-token: write", "assembleProdRelease"):
            self.assertNotIn(forbidden, workflow)
        # Explicitly requested debug APK artifact; never a release or automatic publish.
        self.assertEqual(workflow.count("actions/upload-artifact@"), 1)
        upload = workflow.split("      - name: Upload development debug APK (not a release)", 1)[1].split("      - name:", 1)[0]
        for fragment in ("if: ${{ inputs.apk_only == true }}",
                         "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
                         "app-dev-debug.apk", "retention-days: 7", "if-no-files-found: error"):
            self.assertIn(fragment, upload)

    def test_android_release_remains_explicitly_scaffold_only(self):
        workflow = (ROOT / ".github/workflows/android-signed-release.yml").read_text()
        self.assertIn("scaffold only", workflow.lower())
        self.assertIn("no build, test, signing, or release", workflow.lower())
        self.assertNotIn("${{ secrets.", workflow)


if __name__ == "__main__":
    unittest.main()
