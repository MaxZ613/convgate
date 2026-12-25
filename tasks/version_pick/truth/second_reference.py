"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Versions are never turned into sort keys: two of them are compared step by step, and places in the lists are found by
counting the releases that come before.
"""
import json
import re
from datetime import date, timedelta

ORDER = ["preview", "beta", "rc", None, "fix"]
FORM = re.compile(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?(?:-([a-z]+)(\d*))?")


def _read(version):
    *parts, stage, counter = FORM.fullmatch(version).groups()
    return {"parts": [int(part or "0") for part in parts], "stage": stage, "counter": int(counter) if counter else 1}


def _compare(a, b, parts=4):
    """-1, 0 or 1. With fewer than 4 parts, only those are looked at and the stage isn't."""
    a, b = _read(a), _read(b)
    for i in range(parts):
        if a["parts"][i] != b["parts"][i]:
            return -1 if a["parts"][i] < b["parts"][i] else 1
    return 0


def _full(a, b):
    by_number = _compare(a, b)
    if by_number:
        return by_number
    a, b = _read(a), _read(b)
    steps = ORDER.index(a["stage"]) - ORDER.index(b["stage"]) or a["counter"] - b["counter"]
    return (steps > 0) - (steps < 0)


def _unfinished(version):
    return any(f"-{stage}" in version for stage in ("preview", "beta", "rc"))


def _breaks(version, limit):
    bound = limit["version"]
    match limit["kind"]:
        case "from":
            return _full(version, bound) < 0
        case "below":
            if "-" not in bound and _unfinished(version) and _compare(version, bound) == 0:
                return True
            return _full(version, bound) >= 0
        case "upto":
            return _compare(version, bound, len(bound.split("."))) > 0
        case "not":
            return _full(version, bound) == 0


def _offered(release, data):
    version = release["version"]
    if any(_breaks(version, limit) for limit in data["limits"]):
        return False
    if _unfinished(version) and not any(
        limit["kind"] == "from" and _unfinished(limit["version"]) and _compare(version, limit["version"]) == 0
        for limit in data["limits"]
    ):
        return False
    if release["withdrawn"] and (data["current"] is None or _full(version, data["current"]) != 0):
        return False
    last_waiting_day = date.fromisoformat(release["released"]) + timedelta(days=data["wait"])
    return "-fix" in version or date.fromisoformat(data["today"]) > last_waiting_day


def reference(data):
    offer = [release for release in data["releases"] if _offered(release, data)]
    rows = [None] * len(offer)
    for release in offer:
        before = 0
        for other in offer:
            order = _full(other["version"], release["version"])
            before += order > 0 or (order == 0 and other["build"] < release["build"])
        rows[before] = {"version": release["version"], "build": release["build"]}

    def line(row):
        return int(re.match(r"\d+", row["version"])[0])

    current = data["current"]
    able = [row for row in rows if current is None or _full(row["version"], current) >= 0]
    able = [row for row in able if not any(line(other) > line(row) if current is None else line(other) < line(row)
                                           for other in able)]
    # `able` starts with the highest version, and its last equal one has the highest build.
    pick = [row for row in able if _full(row["version"], able[0]["version"]) == 0][-1] if able else None
    return {"offered": rows, "pick": pick}


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
