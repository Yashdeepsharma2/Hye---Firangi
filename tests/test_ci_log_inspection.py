"""Synthetic unit tests for manual own-run CI log inspection."""
import importlib.util
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("own_ci_logs", ROOT / "backend-api/tools/inspect_disposable_ci_logs.py")
inspector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inspector)


class CiLogInspectionTests(unittest.TestCase):
    def test_validates_context_and_limits_to_completed_same_run_jobs(self):
        inspector.validate_context("owner/repo", "123", "arena/example")
        for repo, run in (("a/../../x", "123"), ("a/b?x=1", "123"), ("a/b", "0"), ("a/b", "1/2")):
            with self.assertRaises(ValueError): inspector.validate_context(repo, run, "arena/example")
        for branch in ("bad?ref", "a/../b", "a//b", "-bad", "trailing/"):
            with self.assertRaises(ValueError): inspector.validate_context("a/b", "123", branch)
        runs = {"workflow_runs": [
            {"id": 123, "head_branch": "arena/example", "event": "workflow_dispatch", "status": "completed", "conclusion": "success"},
            {"id": 122, "head_branch": "other", "event": "workflow_dispatch", "status": "completed", "conclusion": "success"},
            {"id": 121, "head_branch": "arena/example", "event": "workflow_dispatch", "status": "completed", "conclusion": "success"},
        ]}
        self.assertEqual("121", inspector.select_prior_run(runs, "arena/example", "123"))
        with self.assertRaises(ValueError): inspector.select_prior_run(runs, "not-found", "123")
        jobs = [{"name": name, "id": i, "run_id": 123, "status": "completed", "conclusion": "success"}
                for i, name in enumerate(inspector.TARGETS, 1)]
        self.assertEqual({"tests": 1, "mongo-integration": 2}, inspector.selected_jobs({"jobs": jobs}, "123"))
        for bad in (jobs[:1], jobs + [jobs[0]], [jobs[0], {**jobs[1], "run_id": 124}],
                    [jobs[0], {**jobs[1], "conclusion": "failure"}],
                    [jobs[0], {**jobs[1], "id": True}]):
            with self.assertRaises(ValueError): inspector.selected_jobs({"jobs": bad}, "123")

    def test_extracts_only_fixed_counts_and_rejects_missing_or_ambiguous(self):
        a = "2026-01-01T00:00:00Z 999 passed, 100 skipped, 9 warnings in 4.21s\n"
        b = "2026-01-01T00:00:00Z Replica job recorded 1100 tests and no skips\n"
        self.assertEqual((999, 1100), inspector.inspect_logs(a, b))
        for logs in (("", b), (a, ""), (a + a, b), (a, b + b), ("0 passed in 1.0s", b)):
            with self.assertRaises(ValueError): inspector.inspect_logs(*logs)

    def test_cli_download_does_not_disclose_failure_or_raw_log(self):
        def failed(*args, **kwargs):
            return mock.Mock(returncode=1, stderr=b"https://example.invalid/?secret=PRIVATE_VALUE EOF")
        with mock.patch.object(inspector.subprocess, "run", side_effect=failed):
            with self.assertRaises(inspector.LogDownloadError) as raised:
                inspector.api_log("a/b", "123", 4)
            self.assertNotIn("PRIVATE_VALUE", raised.exception.category)
            self.assertNotIn("example.invalid", raised.exception.category)
            self.assertIn("eof", raised.exception.category)
        def success(command, **kwargs):
            self.assertEqual(command, ["gh", "run", "view", "123", "--job", "4", "--log", "--repo", "a/b"])
            kwargs["stdout"].write(b"synthetic log")
            return mock.Mock(returncode=0, stderr=b"")
        with mock.patch.object(inspector.subprocess, "run", side_effect=success):
            self.assertEqual("synthetic log", inspector.api_log("a/b", "123", 4))

    def test_workflow_limits_job_to_manual_prior_same_branch_and_read_only(self):
        workflow = (ROOT / ".github/workflows/backend-ci.yml").read_text()
        job = workflow.split("  prior-log-inspection:", 1)[1]
        for required in ("github.event_name == 'workflow_dispatch'", "needs: [tests, mongo-integration]",
                         "actions: read", "contents: read", "persist-credentials: false",
                         "GH_TOKEN: ${{ github.token }}", "inspect_disposable_ci_logs.py"):
            self.assertIn(required, job)
        for forbidden in ("actions: write", "contents: write", "upload-artifact", "${{ secrets."):
            self.assertNotIn(forbidden, job)


if __name__ == "__main__":
    unittest.main()
