"""CI reporter tests use synthetic XML, not actual emulator results."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPORTER = Path(__file__).resolve().parents[1] / "android-app/tools/report_instrumentation_results.py"


spec = importlib.util.spec_from_file_location("reporter", REPORTER)
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)


def required_cases():
    return "".join(f'<testcase classname="{name}" name="required{i}"/>'
                   for name, count in reporter.REQUIRED_CLASSES.items() for i in range(count))


class InstrumentationReporterTest(unittest.TestCase):
    def run_report(self, xml=None):
        with tempfile.TemporaryDirectory() as directory:
            if xml is not None:
                (Path(directory) / "TEST-synthetic.xml").write_text(xml, encoding="utf-8")
            return subprocess.run([sys.executable, str(REPORTER), directory], capture_output=True, text=True)

    def test_reports_fixed_class_counts_for_passing_cases(self):
        result = self.run_report('<testsuite><testcase classname="x.OverlayPermissionTest" name="allowed"/>'
                                 '<testcase classname="x.OverlayPermissionTest" name="denied"/>'
                                 '<testcase classname="x.SignOutUiTest" name="offline"/>' + required_cases() + '</testsuite>')
        self.assertEqual(result.returncode, 0)
        self.assertIn(f'cases={3 + sum(reporter.REQUIRED_CLASSES.values())}, failed=0, skipped=0', result.stdout)
        self.assertIn('OverlayPermissionTest=2', result.stdout)
        self.assertIn('SignOutUiTest=1', result.stdout)
        self.assertIn('AccessibilityBindingTest=0', result.stdout)

    def test_missing_or_duplicate_required_classes_fail_closed(self):
        result = self.run_report('<testsuite><testcase classname="x.C" name="one"/></testsuite>')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Required instrumentation class missing cases', result.stdout)
        duplicate = '<testcase classname="x.C" name="one"/>' * 2
        result = self.run_report('<testsuite>' + required_cases() + duplicate + '</testsuite>')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Duplicate instrumentation test identities', result.stdout)

    def test_empty_skipped_and_failed_reports_fail_closed(self):
        for xml in (None, '<testsuite/>',
                    '<testsuite><testcase classname="x.C" name="a"><skipped/></testcase></testsuite>',
                    '<testsuite><testcase classname="x.C" name="b"><failure>synthetic</failure></testcase></testsuite>'):
            with self.subTest(xml=xml):
                self.assertNotEqual(self.run_report(xml).returncode, 0)


if __name__ == "__main__":
    unittest.main()
