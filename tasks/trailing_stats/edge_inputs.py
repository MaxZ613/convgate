"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- no samples, one sample
- an earlier sample exactly `span` before a sample, one second more and one second less
- samples with the same time, also with the same value
- a restart at the time of a sample that has earlier ones in reach, and one at the time of an earlier sample in reach
- a restart one second before or after a sample; two restarts within reach
- a window with exactly `min_samples` samples, and with one fewer
- a window that reaches `min_samples` only with its missing samples
- a window with exactly `max_missing` missing samples, and with one more
- a window that is usable but for having only missing samples
- exactly `trim_over` values that are not missing, and one more
- a trimmed window in which the highest or lowest value occurs twice
- a mean halfway between two whole numbers, above and below zero
- a value equal to one in the window, or to several
- a value exactly `limit` from the rounded mean, and one less, above and below it
- a flagged sample in the window of a later one, also with the later window unusable because of it
- a missing sample with a usable window
- values -1,000,000 and 1,000,000, times 0 and 2,000,000,000
"""
from fractions import Fraction
from math import ceil, floor

LAST = 2_000_000_000


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    span = rng.choice([1, 5, 10, 10, 20, 60, 1_000_000])
    data = {
        "samples": [], "restarts": [], "span": span,
        "min_samples": rng.choice([1, 1, 2, 2, 3, 4]), "max_missing": rng.choice([0, 1, 1, 2, 3]),
        "trim_over": rng.choice([2, 2, 3, 4, 5]), "limit": rng.choice([1, 2, 5, 10, 10, 50]),
    }
    count = rng.choice([0, 1]) if rng.random() < 0.08 else rng.randint(3, 16)
    if rng.random() < 0.08:
        count = rng.randint(30, 50)
    middle, spread = rng.choice([-20, 0, 0, 20]), rng.choice([1, 3, 8])
    if rng.random() < 0.08:
        middle, spread = rng.choice([-1_000_000, 1_000_000]), 2
    gaps_rate = rng.choice([0.05, 0.15, 0.4])
    time, done, restarts = 0, [], set()  # done: time and value of each sample, the value None if missing or flagged
    for number in range(count):
        kind = rng.random()
        if number and kind < 0.35:
            time = max(time, rng.choice(done)[0] + span + rng.choice([-1, 0, 0, 1]))
        elif number and kind > 0.55:
            time += rng.randint(1, max(1, span // 3))
        if number and rng.random() < 0.12:
            restarts.add(max(0, rng.choice([time, time, time - 1, time + 1, rng.choice(done)[0]])))
        value, flagged = _value(rng, data, _window(done, restarts, time, span), middle, spread, gaps_rate)
        data["samples"].append({"time": time, "value": value})
        done.append((time, None if flagged else value))
    data["restarts"] = sorted(restarts)[:20]
    shift = rng.choice([0, LAST - max([time, *restarts]), rng.randint(0, 100_000), rng.randint(0, 100_000)])
    for sample in data["samples"]:
        sample["time"] += shift
    data["restarts"] = [at + shift for at in data["restarts"]]
    if rng.random() < 0.7:
        rng.shuffle(data["samples"])
        rng.shuffle(data["restarts"])
    return data


def _window(done, restarts, time, span):
    since = max([time - span, *(at for at in restarts if at < time)])
    return [value for at, value in done if since <= at < time]


def _value(rng, data, window, middle, spread, gaps_rate):
    """A value that sits on an edge of its window, and whether it is flagged. The sums only serve to aim."""
    if rng.random() < gaps_rate:
        return None, False
    plain = _clamp(middle + rng.randint(-spread, spread))
    values = sorted(value for value in window if value is not None)
    missing = len(window) - len(values)
    if not values or len(window) < data["min_samples"] or missing > data["max_missing"]:
        return rng.choice([plain, *values]), False
    kept = values[1:-1] if len(values) > data["trim_over"] else values
    exact = Fraction(sum(kept), len(kept))
    mean = ceil(exact - Fraction(1, 2)) if exact > 0 else floor(exact + Fraction(1, 2))
    distance = rng.choice([data["limit"], data["limit"], data["limit"] - 1]) * rng.choice([-1, 1])
    value = _clamp(rng.choice([plain, plain, rng.choice(values), values[0], values[-1], mean + distance]))
    return value, abs(value - mean) >= data["limit"]


def _clamp(value):
    return max(-1_000_000, min(1_000_000, value))
