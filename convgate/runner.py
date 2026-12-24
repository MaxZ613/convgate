"""Runs one solution on many inputs, in a process of its own.

For trusted, hand-written files ONLY. A separate process protects the results from crashes and prints; it does not
protect this PC. Code written by a model must run in a container: pass a `command` that starts child.py there.
"""
import json
import os
import queue
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

# -s -P and no PYTHON* variables is what -I does, but -I would also ignore the fixed hash seed. Without that seed, a
# solution that depends on set order could get a different verdict on each run.
LOCAL = (sys.executable, "-s", "-P", "-B", str(Path(__file__).with_name("child.py")))
START_LIMIT = 60  # seconds for the process to start, and for the solution's file to load
INPUT_LIMIT = 5  # seconds per input
MAX_TIMEOUTS = 5  # after this many, the remaining inputs are not run
TIMED_OUT = "timed out"
NOT_RUN = "not run"


@dataclass
class Result:
    value: object = None
    error: str | None = None


class _Lost(Exception):
    """The process hung or died."""


class _Child:
    def __init__(self, command):
        env = {name: value for name, value in os.environ.items() if not name.upper().startswith("PYTHON")}
        self.process = subprocess.Popen(
            command, env={**env, "PYTHONHASHSEED": "0"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.lines = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        with self.process.stdout as pipe:
            for line in pipe:
                self.lines.put(line)
        self.lines.put(None)

    def ask(self, value, limit):
        try:
            self.process.stdin.write(json.dumps(value).encode() + b"\n")
            self.process.stdin.flush()
        except OSError:
            raise _Lost("the process died") from None
        return self.reply(limit)

    def reply(self, limit):
        try:
            line = self.lines.get(timeout=limit)
        except queue.Empty:
            raise _Lost(f"{TIMED_OUT} after {limit} s") from None
        if line is None:
            raise _Lost("the process died")
        try:
            return json.loads(line)
        except (ValueError, RecursionError) as error:  # such as an integer too long to read back
            return {"error": f"unreadable result: {error}"}

    def close(self):
        self.process.kill()
        self.process.wait()
        try:
            self.process.stdin.close()
        except OSError:
            pass


def _start(command, source):
    """A child that has loaded the solution, and the load error if there was one."""
    child = _Child(command)
    try:
        child.reply(START_LIMIT)
    except _Lost as lost:
        child.close()
        raise RuntimeError(f"could not start {command[0]}: {lost}") from None  # our fault, not the solution's
    try:
        return child, child.ask(source, START_LIMIT).get("error")
    except _Lost as lost:
        return child, str(lost)


def run(path, inputs, command=LOCAL, input_limit=None):
    """One Result per input, in order. Results are what JSON makes of them, so a tuple counts as a list."""
    source = Path(path).read_text(encoding="utf-8-sig")
    results, timeouts, child = [], 0, None
    try:
        for data in inputs:
            if timeouts == MAX_TIMEOUTS:
                results.append(Result(error=NOT_RUN))
                continue
            if child is None:
                child, load_error = _start(command, source)
                if load_error:
                    return [Result(error=f"does not load: {load_error}")] * len(inputs)
            try:
                results.append(Result(**child.ask(data, input_limit or INPUT_LIMIT)))
            except _Lost as why:
                results.append(Result(error=str(why)))
                child.close()
                child, timeouts = None, timeouts + str(why).startswith(TIMED_OUT)
    finally:
        if child:
            child.close()
    return results
