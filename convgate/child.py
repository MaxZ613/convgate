"""Runs inside the solution's own process. Standard library only, and no imports from this repo.

One JSON value per line. In: the solution's source, then one input per line. Out: null once started, then one
{"value": ...} or {"error": "..."} for the source and for each input.
"""
import json
import os
import sys
import types


def main():
    requests = os.fdopen(os.dup(0), "rb")
    replies = os.fdopen(os.dup(1), "wb")
    # From here on, whatever the solution prints or reads goes nowhere and can't reach the two pipes above.
    nowhere = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(nowhere, fd)
    sys.stdin = open(os.devnull, encoding="utf-8")
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8", errors="backslashreplace")

    def reply(value):
        replies.write(json.dumps(value, allow_nan=False).encode() + b"\n")
        replies.flush()

    def attempt(function, argument):
        try:
            reply({"value": function(argument)})
        except BaseException as error:  # SystemExit too: a solution calling exit() is a crash on this input only
            reply({"error": f"{type(error).__name__}: {error}"[:300]})

    module = types.ModuleType("solution")
    sys.modules["solution"] = module

    def load(source):
        exec(compile(source, "solution.py", "exec"), module.__dict__)
        module.solve  # a missing solve is a load error

    reply(None)
    attempt(load, json.loads(requests.readline()))
    for line in requests:
        attempt(lambda data: module.solve(data), json.loads(line))


main()
