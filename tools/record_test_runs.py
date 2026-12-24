"""Pytest plugin: records each run's counts in <main checkout>/.mc/test-runs.jsonl for the user's dashboard.

Two JSON lines per run (start, end), holding counts and test ids only, never test output. Recording never fails a run.
MC_TEST_RECORD=1 always records, 0 never does; otherwise it records everywhere but in a linked git worktree.
"""
import json
import os
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

MAX_IDS = 50
MAX_BYTES = 8000


def _git(cwd, *args):
    """Git's output, or None if git can't answer."""
    try:
        done = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=", *args],
            cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def _record_file(root):
    """Where to record, or None when this run is not recorded."""
    switch = os.environ.get("MC_TEST_RECORD")
    if switch == "0":
        return None
    answer = _git(root, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")
    dirs = answer.splitlines() if answer else []
    if len(dirs) != 2:
        return Path(root) / ".mc" / "test-runs.jsonl"
    git_dir, common_dir = (Path(d).resolve() for d in dirs)
    if git_dir != common_dir and switch != "1":
        return None
    return common_dir.parent / ".mc" / "test-runs.jsonl"


def _is_full_suite(config):
    narrowing = ("keyword", "markexpr", "lf", "deselect", "ignore", "ignore_glob")
    if any(getattr(config.option, name, None) for name in narrowing):
        return False
    tests = (config.rootpath / "tests").resolve()
    start = config.invocation_params.dir
    return bool(config.args) and all((start / arg).resolve() == tests for arg in config.args)


class Recorder:
    def __init__(self, config, path):
        self.config = config
        self.path = path
        self.run = str(uuid.uuid4())
        self.counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
        self.failed_ids = []
        self.warned = False

    def _write(self, event, **fields):
        line = {"v": 1, "suite": "pytest", "run": self.run, "event": event, "started_at": self.started_at, **fields}
        try:
            data = json.dumps(line).encode()
            while len(data) >= MAX_BYTES and line.get("failed_ids"):
                line["failed_ids"].pop()
                data = json.dumps(line).encode()
            self.path.parent.mkdir(exist_ok=True)
            with open(self.path, "ab", buffering=0) as f:
                f.write(data + b"\n")
        except Exception as e:
            if not self.warned:
                self.warned = True
                print(f"warning: test run not recorded ({type(e).__name__})")

    def _add(self, kind, nodeid=None):
        self.counts[kind] += 1
        if nodeid and nodeid not in self.failed_ids and len(self.failed_ids) < MAX_IDS:
            self.failed_ids.append(nodeid)

    def pytest_sessionstart(self):
        self.started_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        self.clock = time.monotonic()
        self._write("start")

    def pytest_collectreport(self, report):
        if report.failed:
            self._add("errors", report.nodeid)
        elif report.skipped:
            self._add("skipped")

    def pytest_runtest_logreport(self, report):
        if report.failed:
            self._add("failed" if report.when == "call" else "errors", report.nodeid)
        elif report.skipped:
            self._add("skipped")
        elif report.when == "call":
            self._add("passed")

    def pytest_sessionfinish(self, session, exitstatus):
        root = self.config.rootpath
        status = _git(root, "status", "--porcelain")
        self._write(
            "end",
            duration_s=round(time.monotonic() - self.clock, 3),
            **self.counts,
            exit=int(exitstatus),
            cut_short=bool(int(exitstatus) == 2 or session.shouldstop or session.shouldfail),
            commit=_git(root, "rev-parse", "--verify", "HEAD"),
            dirty=None if status is None else bool(status),
            failed_ids=self.failed_ids,
            full_suite=_is_full_suite(self.config),
        )


def pytest_configure(config):
    if hasattr(config, "workerinput") or config.option.collectonly:
        return  # a parallel worker (its main process records), or nothing is run
    path = _record_file(config.rootpath)
    if path:
        config.pluginmanager.register(Recorder(config, path), "record-test-runs")
