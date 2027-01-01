"""Contract tests for the synthetic Android permission matrix reporter."""
import importlib.util
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("permission_report", ROOT / "android-app/tools/report_permission_matrix.py")
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)


class PermissionMatrixReportTest(unittest.TestCase):
    def write_results(self, directory, *, omit=None, failure=None, duplicate=False):
        root = Element("testsuite")
        for name in reporter.REQUIRED:
            if name == omit:
                continue
            case = SubElement(root, "testcase", {"classname": name, "name": "fixture"})
            if name == failure:
                SubElement(case, "skipped")
            if duplicate and name == next(iter(reporter.REQUIRED)):
                SubElement(root, "testcase", {"classname": name, "name": "fixture"})
        ElementTree(root).write(Path(directory) / "TEST-results.xml")

    def test_complete_results_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            self.write_results(directory)
            with contextlib.redirect_stdout(io.StringIO()):
                reporter.main(directory)

    def test_empty_missing_skipped_or_duplicate_results_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
                reporter.main(directory)
            first = next(iter(reporter.REQUIRED))
            for options in ({"omit": first}, {"failure": first}, {"duplicate": True}):
                self.write_results(directory, **options)
                with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
                    reporter.main(directory)

    def test_manual_workflow_covers_selected_versions(self):
        workflow = (ROOT / ".github/workflows/android-permissions-matrix.yml").read_text()
        self.assertIn("api: [28, 32, 33, 35]", workflow)
        self.assertIn("tools/report_permission_matrix.py", workflow)
        self.assertIn("workflow_dispatch", workflow)
        for name in reporter.REQUIRED:
            self.assertIn(name, workflow)
