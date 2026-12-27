"""Targeted inputs: small, with many samples at the places where a rule of spec.md begins or ends."""

LAST = 2_000_000_000
LARGEST = 1_000_000


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.06:
        return _extreme(rng)
    count = rng.randint(30, 60) if kind < 0.14 else rng.randint(9, 20)
    step = rng.choice([1, 1, 2, 10, 60, 3600])
    slots = max(5, round(count * rng.uniform(0.5, 0.9)))
    first = rng.choice([0, 0, rng.randint(0, 50), rng.randint(1_000, 100_000), LAST - slots * step - 1])
    width = rng.randint(2, max(3, min(12, slots - 1)))
    limit = rng.choice([1, 2, 3, 4, 5, 6, 8, 12, 25, 60])
    center = rng.choice([0, 0, 1, -1, 7, -7, rng.randint(-60, 60)])
    spread = rng.choice([1, 2, max(1, limit // 2), max(1, limit - 1)])
    odd = rng.choice([0.1, 0.2, 0.35])
    gaps = rng.choice([0.05, 0.1, 0.25])

    samples = []
    for _ in range(count):
        time = first + step * rng.randint(0, slots)
        if step > 1 and rng.random() < 0.1:
            time += rng.choice([1, step - 1])
        samples.append({"time": min(time, LAST), "value": _value(rng, center, spread, limit, odd, gaps)})
    if rng.random() < 0.5:  # two samples of one time, on both sides of the center
        time = rng.choice(samples)["time"]
        samples += [{"time": time, "value": center - limit}, {"time": time, "value": center + limit}]
    if rng.random() < 0.3:
        samples.append(dict(rng.choice(samples)))
    rng.shuffle(samples)

    restarts = set()
    for _ in range(rng.choice([0, 1, 1, 2, 3])):
        time = rng.choice(samples)["time"] + rng.choice([0, 0, 0, 1, -1])
        restarts.add(min(max(time, 0), LAST))
    restarts = sorted(restarts)
    rng.shuffle(restarts)
    return {
        "samples": samples,
        "restarts": restarts,
        "span": step * width,
        "min_samples": rng.choice([1, 2, 2, 3, 3, 4, 5]),
        "max_missing": rng.choice([0, 1, 1, 2, 2, 3, 5]),
        "trim_over": rng.choice([2, 2, 3, 3, 4, 5, 6, 8]),
        "limit": limit,
    }


def _value(rng, center, spread, limit, odd, gaps):
    if rng.random() < gaps:
        return None
    if rng.random() < odd:
        return center + rng.choice([-1, 1]) * (limit + rng.choice([-1, 0, 0, 1, limit, 5 * limit]))
    return center + rng.randint(-spread, spread)


def _extreme(rng):
    """Few samples, with the largest numbers that are allowed."""
    span = rng.choice([1, LARGEST])
    first = rng.choice([0, LAST - 4 * span])
    values = [-LARGEST, LARGEST, LARGEST - 1, 1 - LARGEST, 0, None]
    times = [first + rng.randint(0, 4) * span for _ in range(rng.randint(0, 12))]
    return {
        "samples": [{"time": time, "value": rng.choice(values)} for time in times],
        "restarts": rng.sample([0, first + span, first + 2 * span, LAST], rng.randint(0, 2)),
        "span": span,
        "min_samples": rng.choice([1, 2, 200]),
        "max_missing": rng.choice([0, 1, 200]),
        "trim_over": rng.choice([2, 3, 200]),
        "limit": rng.choice([1, LARGEST - 1, LARGEST]),
    }
