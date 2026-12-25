"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Goes back in time by recursion: whether a sample is flagged is looked up only when a later window asks for it.
"""
import json
from fractions import Fraction
from functools import cache


def reference(data):
    samples = data["samples"]

    def in_window(old, new):
        """Is sample number `old` in the window of sample number `new`?"""
        then, now = samples[old]["time"], samples[new]["time"]
        cut = any(then < restart < now for restart in data["restarts"])
        return then != now and 0 <= now - then <= data["span"] and not cut

    @cache
    def row(new):
        window = [old for old in range(len(samples)) if in_window(old, new)]
        good = [samples[old]["value"] for old in window if samples[old]["value"] is not None and not row(old)["flagged"]]
        gone = len(window) - len(good)
        entry = {"time": samples[new]["time"], "samples": len(window), "missing": gone,
                 "mean": None, "rank": None, "flagged": False}
        if len(window) < data["min_samples"] or gone > data["max_missing"] or not good:
            return entry

        total, number = sum(good), len(good)
        if number > data["trim_over"]:
            total, number = total - max(good) - min(good), number - 2
        exact = Fraction(total, number)
        around = range(int(exact) - 1, int(exact) + 2)
        entry["mean"] = min(around, key=lambda whole: (abs(exact - whole), abs(whole)))

        own = samples[new]["value"]
        if own is not None:
            ladder = sorted([*good, own])
            entry["rank"] = len(ladder) - ladder.index(own)
            entry["flagged"] = not entry["mean"] - data["limit"] < own < entry["mean"] + data["limit"]
        return entry

    by_time = {}
    for number in sorted(range(len(samples)), key=lambda i: samples[i]["time"]):
        by_time.setdefault(samples[number]["time"], []).append(row(number))
    return [entry for time in reversed(by_time) for entry in by_time[time]]


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
