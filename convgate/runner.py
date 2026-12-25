"""Runs one solution on many inputs, in a process of its own.

`command_for` alone decides where a file runs. Hand-written, trusted files run as a local process: that protects the
results from crashes and prints, but not this PC. Files in an `attempts` folder were written by a model. They run in a
container (container.py), and asking for anything else is refused.

What the solution can still do, wherever it runs: it shares a process with child.py, so it can find the reply pipe and
write to it. That is not prevented. It gains nothing over returning the same values, because replies only ever hold its
own answers, and it never sees the right ones. What is prevented is a forged reply doing more than that: each reply must
be one well-formed result of limited size and depth, it can't claim "not run" or "timed out", and too many or too few
replies can't hang the runner or fill this PC's memory. Extra replies shift its later answers, which only hurts itself.

Every process gets the same hash seed and the same time zone, which is not UTC (see FIXED_ENV).
"""
import json
import math
import os
import queue
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

from convgate.container import FIXED_ENV, Container, client_options

# -s -P and no PYTHON* variables is what -I does, but -I would also ignore the fixed hash seed. Without that seed, a
# solution that depends on set order could get a different verdict on each run.
LOCAL = (sys.executable, "-s", "-P", "-B", str(Path(__file__).with_name("child.py")))
DOCKER = "docker"  # in place of a command: a new container for every process
START_LIMIT = 60  # seconds for the process to start, and for the solution's file to load
INPUT_LIMIT = 5  # seconds per input
MAX_TIMEOUTS = 5  # after this many, the remaining inputs are not run
MAX_DEATHS = 20  # the same, for a process that died or was given up on for another reason
MAX_REPLY = 1_000_000  # bytes per result
MAX_REPLIES = 20_000_000  # bytes per run; decoded, that can take about 30 times as much memory
MAX_DEPTH = 50  # lists within lists; deeper ones would break code that walks the result
TIMED_OUT = "timed out"
NOT_RUN = "not run"
DIED = "the process died"


@dataclass
class Result:
    value: object = None
    error: str | None = None


class _Lost(Exception):
    """The process hung or died, or can't be used any more."""


def untrusted(path):
    """Is this a model's attempt? Looks at the path as given and at where it really leads."""
    path = Path(path)
    return any(part.casefold() == "attempts" for part in (*path.absolute().parts, *path.resolve().parts))


def command_for(path, command=None):
    """The command a file is run with. The only place that decides it."""
    if not untrusted(path):
        return command or LOCAL
    if command not in (None, DOCKER):
        raise ValueError(f"{path} was written by a model and may only run in a container")
    return DOCKER


class _Child:
    def __init__(self, command):
        self.container = self.process = None
        self.closed = False
        self.requests, self.replies = queue.Queue(), queue.Queue(maxsize=2)
        try:
            if command == DOCKER:
                self.container = Container()
                command, options = self.container.command, client_options()
            else:
                env = {name: value for name, value in os.environ.items() if not name.upper().startswith("PYTHON")}
                options = {"env": {**env, **FIXED_ENV}}
            self.process = subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **options,
            )
            threading.Thread(target=self._write, daemon=True).start()
            threading.Thread(target=self._read, daemon=True).start()
            if self.reply(START_LIMIT).strip() != b"null":
                raise _Lost("unexpected first line")
        except _Lost as lost:
            details = self.container.start_error() if self.container else ""
            self.close()
            # Our fault, not the solution's.
            raise RuntimeError(f"could not start {command[0]}: {lost} {details}".rstrip()) from None
        except BaseException:
            self.close()
            raise

    def _write(self):
        """In a thread, because a solution that never reads would block it."""
        try:
            with self.process.stdin as pipe:
                while (line := self.requests.get()) is not None:
                    pipe.write(line)
                    pipe.flush()
        except OSError:
            pass  # it died, which the reader notices

    def _read(self):
        """Holds a few lines of limited length at most, and leaves the rest in the pipe."""
        with self.process.stdout as pipe:
            while not self.closed:
                line = pipe.readline(MAX_REPLY + 1)
                while not self.closed:
                    try:
                        self.replies.put(line, timeout=0.2)
                        break
                    except queue.Full:
                        pass
                if not line or len(line) > MAX_REPLY:
                    return

    def ask(self, value, limit):
        self.requests.put(json.dumps(value).encode() + b"\n")
        return self.reply(limit)

    def reply(self, limit):
        try:
            line = self.replies.get(timeout=limit)
        except queue.Empty:
            raise _Lost(f"{TIMED_OUT} after {limit} s") from None
        if len(line) > MAX_REPLY:
            raise _Lost(f"result over {MAX_REPLY} bytes")
        if not line.endswith(b"\n"):
            raise _Lost(DIED)
        return line

    def why(self, lost):
        if not self.container:
            return str(lost)
        return self.container.why_lost(str(lost), self.process, 5 if str(lost) == DIED else 0)

    def close(self):
        self.closed = True
        self.requests.put(None)
        try:
            if self.container:
                self.container.remove()
        finally:
            if self.process:
                self.process.kill()
                self.process.wait()


def _too_deep(value, left=MAX_DEPTH):
    if not isinstance(value, (list, dict)):
        return False
    return not left or any(_too_deep(item, left - 1) for item in (value.values() if type(value) is dict else value))


def _no_constant(name):
    raise ValueError(f"{name} is not JSON")


def _finite(text):
    number = float(text)
    return number if math.isfinite(number) else _no_constant(text)


def _result(line):
    try:
        reply = json.loads(line, parse_constant=_no_constant, parse_float=_finite)
    except (ValueError, RecursionError) as error:  # such as an integer too long to read back
        return Result(error=f"unreadable result: {error}"[:300])
    match reply:
        case {"error": str(error), **rest} if not rest:
            # Only this module says "not run" or "timed out", and an empty error would look like none.
            return Result(error=f"error: {error}"[:300] if not error or error.startswith((TIMED_OUT, NOT_RUN))
                          else error[:300])
        case {"value": value, **rest} if not rest:
            return Result(error=f"result nested over {MAX_DEPTH} deep") if _too_deep(value) else Result(value)
    return Result(error="unreadable result: not a reply")


def run(path, inputs, command=None, input_limit=None):
    """One Result per input, in order. Results are what JSON makes of them, so a tuple counts as a list."""
    command = command_for(path, command)
    try:
        source = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        return [Result(error=f"does not load: {error}"[:300]) for _ in inputs]
    results, timeouts, deaths, received, child = [], 0, 0, 0, None
    try:
        for data in inputs:
            if timeouts == MAX_TIMEOUTS or deaths == MAX_DEATHS:
                results.append(Result(error=NOT_RUN))
                continue
            loading = child is None
            try:
                if loading:
                    child = _Child(command)
                    load_error = _result(child.ask(source, START_LIMIT)).error
                    if load_error:
                        return [Result(error=f"does not load: {load_error}")] * len(inputs)
                    loading = False
                line = child.ask(data, input_limit or INPUT_LIMIT)
                received += len(line)
                results.append(_result(line) if received <= MAX_REPLIES
                               else Result(error=f"results over {MAX_REPLIES} bytes in all"))
            except _Lost as lost:
                why = child.why(lost)
                if loading:
                    return [Result(error=f"does not load: {why}")] * len(inputs)
                results.append(Result(error=why))
                child.close()
                child = None
                if why.startswith(TIMED_OUT):
                    timeouts += 1
                else:
                    deaths += 1
    finally:
        if child:
            child.close()
    return results
