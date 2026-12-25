"""Work through the stretches between restarts, sliding a sorted list of values over each."""

from bisect import bisect_left, insort
from math import inf


def nearest(total, count):
    """total / count to the nearest whole number, halves towards zero."""
    sign = -1 if total < 0 else 1
    return sign * -((count - 2 * abs(total)) // (2 * count))


def solve(data):
    order = sorted(enumerate(data["samples"]), key=lambda pair: pair[1]["time"])
    bounds = [-inf, *sorted(data["restarts"]), inf]
    flagged = set()
    result = {}
    for low, high in zip(bounds, bounds[1:]):
        # Samples at `low` are in the windows of this stretch, but get their own entry in the one before.
        pool = [(i, s) for i, s in order if low <= s["time"] <= high]
        slide(pool, low, data, flagged, result)
    return [result[i] for i, _ in sorted(order, key=lambda pair: (-pair[1]["time"], pair[0]))]


def slide(pool, low, data, flagged, result):
    values = []
    total = missing = 0
    head = tail = 0  # the window is pool[tail:head]
    for i, sample in pool:
        now, own = sample["time"], sample["value"]
        if now == low:
            continue
        while pool[head][1]["time"] < now:
            j, entering = pool[head]
            head += 1
            if entering["value"] is None or j in flagged:
                missing += 1
            else:
                insort(values, entering["value"])
                total += entering["value"]
        while tail < head and pool[tail][1]["time"] < now - data["span"]:
            j, leaving = pool[tail]
            tail += 1
            if leaving["value"] is None or j in flagged:
                missing -= 1
            else:
                del values[bisect_left(values, leaving["value"])]
                total -= leaving["value"]

        entry = {"time": now, "samples": head - tail, "missing": missing, "mean": None, "rank": None, "flagged": False}
        result[i] = entry
        if head - tail < data["min_samples"] or missing > data["max_missing"] or not values:
            continue
        if len(values) > data["trim_over"]:
            entry["mean"] = nearest(total - values[0] - values[-1], len(values) - 2)
        else:
            entry["mean"] = nearest(total, len(values))
        if own is not None:
            entry["rank"] = len(values) - bisect_left(values, own) + 1
            if not -data["limit"] < own - entry["mean"] < data["limit"]:
                entry["flagged"] = True
                flagged.add(i)
