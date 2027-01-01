"""Offline unit checks for the emulator XML reporter."""
import importlib.util
from pathlib import Path

import pytest

path = Path(__file__).resolve().parents[2] / "android-app/tools/report_instrumentation_results.py"
spec = importlib.util.spec_from_file_location("emulator_reporter", path)
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)


def test_rejects_no_reports_skips_and_failures(tmp_path, capsys):
    with pytest.raises(SystemExit):
        reporter.main(tmp_path)
    path = tmp_path / "TEST-a.xml"
    for child in ("<skipped/>", "<failure>synthetic error</failure>"):
        path.write_text(f'<testsuite><testcase classname="C" name="test">{child}</testcase></testsuite>')
        with pytest.raises(SystemExit):
            reporter.main(tmp_path)
    assert "synthetic error" in capsys.readouterr().out


def test_accepts_nonempty_success_and_escapes_controls(tmp_path, capsys):
    required = "".join(f'<testcase classname="{name}" name="case{i}"/>'
                       for name, count in reporter.REQUIRED_CLASSES.items() for i in range(count))
    (tmp_path / "TEST-a.xml").write_text('<testsuite><testcase classname="C" name="test"/>' + required + '</testsuite>')
    reporter.main(tmp_path)
    assert f"{1 + sum(reporter.REQUIRED_CLASSES.values())} passing" in capsys.readouterr().out
    reporter.annotation("hello\n::warning::bad%")
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "%25" in lines[0]
