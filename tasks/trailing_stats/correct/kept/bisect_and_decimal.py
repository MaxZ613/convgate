"""Find the edges of each window by bisection in the sorted times; round with decimal and rank by position."""

from bisect import bisect_left
from decimal import ROUND_HALF_DOWN, Decimal


def window_mean(values, trim_over):
    values = list(values)
    if len(values) > trim_over:
        values.remove(max(values))
        values.remove(min(values))
    # At most 200 values, so a quotient that isn't a half is at least 1/400 away from one.
    return int((Decimal(sum(values)) / len(values)).quantize(Decimal(1), rounding=ROUND_HALF_DOWN))


def last_place(own, values):
    ranking = sorted([own, *values])
    return len(ranking) - ranking.index(own)


def solve(data):
    ordered = sorted(data["samples"], key=lambda s: s["time"])
    times = [s["time"] for s in ordered]
    restarts = sorted(data["restarts"])
    usable_values = []  # value of each sample as later windows see it
    groups = {}

    for sample in ordered:
        t = sample["time"]
        since = t - data["span"]
        earlier_restarts = bisect_left(restarts, t)
        if earlier_restarts:
            since = max(since, restarts[earlier_restarts - 1])
        window = usable_values[bisect_left(times, since):bisect_left(times, t)]
        values = [v for v in window if v is not None]
        gaps = window.count(None)

        usable = bool(values) and len(window) >= data["min_samples"] and gaps <= data["max_missing"]
        mean = window_mean(values, data["trim_over"]) if usable else None
        ranked = usable and sample["value"] is not None
        rank = last_place(sample["value"], values) if ranked else None
        flagged = ranked and abs(sample["value"] - mean) >= data["limit"]

        usable_values.append(None if flagged else sample["value"])
        groups.setdefault(t, []).append(
            {"time": t, "samples": len(window), "missing": gaps, "mean": mean, "rank": rank, "flagged": flagged}
        )
    return [entry for t in reversed(groups) for entry in groups[t]]
