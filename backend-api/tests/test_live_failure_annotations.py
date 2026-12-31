"""The CI failure reporter must not export arbitrary test output."""
import importlib.util
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "annotate_live_failures", Path(__file__).resolve().parents[1] / "tools" / "annotate_live_failures.py"
)
reporter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reporter)


def test_only_dedicated_synthetic_test_failure_details_are_reported(tmp_path, capsys):
    report = tmp_path / "results.xml"
    report.write_text('''<testsuites><testsuite>
      <testcase classname="backend-api.tests.test_live_database_additional" name="test_example">
        <failure>E   AssertionError: synthetic%value</failure>
      </testcase>
      <testcase classname="backend-api.tests.test_live_cleanup_concurrency" name="test_cleanup">
        <failure>E   CLEANUP_SYNTHETIC</failure>
      </testcase>
      <testcase classname="backend-api.tests.test_other" name="test_other">
        <failure>E   CANARY_DO_NOT_EXPORT</failure>
      </testcase>
      <testcase classname="backend-api.tests.test_live_database_additional" name="test_pass"/>
    </testsuite></testsuites>''')
    reporter.main(str(report))
    result = capsys.readouterr().out
    assert "test_example" in result and "synthetic%25value" in result
    assert "test_cleanup" in result and "CLEANUP_SYNTHETIC" in result
    assert "test_other" in result and "CANARY_DO_NOT_EXPORT" not in result
    assert "test_pass" not in result


def test_annotation_control_characters_cannot_inject_new_command(capsys):
    reporter.emit("failure\n::warning::injected%")
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and lines[0].startswith("::error title=")
    assert "%25" in lines[0]
