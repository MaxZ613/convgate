"""Inputs in which window ends, equal times, restarts, halves and the four thresholds meet often."""

LAST = 2_000_000_000
MOST = 1_000_000


def generate(rng):
    """One input. `rng` is a random.Random."""
    size = rng.random()
    if size < 0.02:
        n = rng.randint(0, 3)
    elif size < 0.87:
        n = rng.randint(16, 34)
    elif size < 0.97:
        n = rng.randint(40, 80)
    else:
        n = rng.randint(120, 200)

    # Times lie on a grid and the span is a whole number of steps.
    step = rng.choice([1, 1, 2, 5, 10, 60, 3600, 100_000])
    places = max(2, round(n / rng.uniform(1.2, 2.2)))
    steps = rng.randint(2, 6)
    start = rng.choice([0, 0, rng.randint(1, 1000), rng.randint(0, LAST - step * places), LAST - step * places])
    samples = []
    center, spread, limit = _level(rng)
    for _ in range(n):
        time = start + step * rng.randint(0, places)
        if step > 1 and rng.random() < 0.1:
            time += rng.choice([-1, 1])
        samples.append({"time": _within(time, 0, LAST), "value": _value(rng, center, spread, limit)})

    # Sometimes a stretch longer than a window holds missing values only.
    max_missing = rng.choice([0, 1, 1, 2, 2, 3, 4])
    if rng.random() < 0.25:
        first = start + step * rng.randint(0, places)
        for sample in samples:
            if first <= sample["time"] <= first + step * (steps + 1):
                sample["value"] = None
        max_missing = rng.randint(4, 12)

    restarts = set()
    for _ in range(rng.choice([0, 1, 1, 2, 2, 3, 3, 20 if n > 60 else 4])):
        time = start + step * rng.randint(0, places)
        if samples and rng.random() < 0.6:
            time = rng.choice(samples)["time"]
        if rng.random() < 0.25:
            time += rng.choice([-1, 1])
        restarts.add(_within(time, 0, LAST))
    restarts = sorted(restarts)
    rng.shuffle(restarts)
    return {
        "samples": samples,
        "restarts": restarts,
        "span": step * steps,
        "min_samples": rng.choice([1, 2, 2, 3, 3, 4, 5]),
        "max_missing": max_missing,
        "trim_over": rng.choice([2, 3, 3, 4, 4, 5, 6, 8]),
        "limit": limit,
    }


def _level(rng):
    """(center, spread, limit) of the values."""
    if rng.random() < 0.06:
        spread = rng.randint(1000, MOST)
        return 0, spread, rng.randint(spread // 2, spread)
    spread = rng.randint(3, 9)
    center = rng.choice([0, 0, 0, 1, -1, spread, -spread, rng.randint(-60, 60), rng.randint(-MOST, MOST)])
    return center, spread, rng.randint(spread - 1, spread + 3)


def _value(rng, center, spread, limit):
    kind = rng.random()
    if kind < 0.12:
        return None
    value = center + rng.randint(-spread, spread)
    if kind < 0.2:
        value += rng.choice([-1, 1]) * rng.randint(limit, 3 * limit)
    return _within(value, -MOST, MOST)


def _within(number, low, high):
    return max(low, min(high, number))
