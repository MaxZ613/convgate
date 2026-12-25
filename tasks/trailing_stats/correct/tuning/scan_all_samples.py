"""For each sample in order of time, pick its window out of all samples with a plain filter."""

from fractions import Fraction


def round_half_to_zero(value):
    size = abs(value)
    whole = size.numerator // size.denominator
    if size - whole > Fraction(1, 2):
        whole += 1
    return -whole if value < 0 else whole


def solve(data):
    samples = data["samples"]
    effective = [s["value"] for s in samples]  # flagged samples become None
    entries = [None] * len(samples)

    for i in sorted(range(len(samples)), key=lambda k: samples[k]["time"]):
        now = samples[i]["time"]
        begin = max([now - data["span"]] + [r for r in data["restarts"] if r < now])
        window = [effective[k] for k, s in enumerate(samples) if begin <= s["time"] < now]
        present = sorted(v for v in window if v is not None)
        missing = len(window) - len(present)

        mean = rank = None
        flagged = False
        if len(window) >= data["min_samples"] and missing <= data["max_missing"] and present:
            used = present[1:-1] if len(present) > data["trim_over"] else present
            mean = round_half_to_zero(Fraction(sum(used), len(used)))
            own = samples[i]["value"]
            if own is not None:
                rank = 1 + sum(v >= own for v in present)
                flagged = abs(own - mean) >= data["limit"]
        if flagged:
            effective[i] = None
        entries[i] = {
            "time": now,
            "samples": len(window),
            "missing": missing,
            "mean": mean,
            "rank": rank,
            "flagged": flagged,
        }
    return sorted(entries, key=lambda e: -e["time"])
