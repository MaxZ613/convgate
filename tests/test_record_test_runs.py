import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

SAMPLE = """
import pytest

@pytest.fixture
def broken():
    raise RuntimeError("secret output")

def test_ok(): pass
def test_bad(): assert False, "secret output"
def test_error(broken): pass
@pytest.mark.skip
def test_skipped(): pass
"""


def test_records_runs_and_respects_the_switch(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "conftest.py").write_text('pytest_plugins = ["tools.record_test_runs"]\n')
    (tmp_path / "tests" / "test_sample.py").write_text(SAMPLE)
    (tmp_path / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    record = tmp_path / ".mc" / "test-runs.jsonl"

    def run(switch, *args):
        env = {**os.environ, "PYTHONPATH": str(REPO), "MC_TEST_RECORD": switch}
        command = [sys.executable, "-m", "pytest", "-q", *args]
        return subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, timeout=60).returncode

    assert run("0") == 1
    assert not record.exists()

    assert run("1") == 1
    assert "secret output" not in record.read_text()
    start, end = map(json.loads, record.read_text().splitlines())
    assert (start["event"], end["event"]) == ("start", "end")
    assert start["run"] == end["run"]
    assert start["started_at"] == end["started_at"] and start["started_at"].endswith("Z")
    assert {k: end[k] for k in ("passed", "failed", "errors", "skipped", "exit")} == {
        "passed": 1, "failed": 1, "errors": 1, "skipped": 1, "exit": 1,
    }
    assert end["failed_ids"] == ["tests/test_sample.py::test_bad", "tests/test_sample.py::test_error"]
    assert end["full_suite"] is True and end["cut_short"] is False
    assert end["commit"] is None and end["dirty"] is True

    assert run("1", "-k", "ok") == 0
    end = json.loads(record.read_text().splitlines()[-1])
    assert end["passed"] == 1 and end["full_suite"] is False
