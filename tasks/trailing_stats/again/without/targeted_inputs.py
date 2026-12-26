"""Allowed inputs for trailing_stats that sit on the edges named in spec.md. Every choice goes through `rng`."""

LAST = 2_000_000_000


def generate(rng):
    """One input. `rng` is a random.Random."""
    roll = rng.random()
    if roll < 0.03:
        return _tiny(rng)
    if roll < 0.08:
        return _large(rng)
    return _usual(rng)


def _usual(rng):
    """A stretch with a known mean and samples exactly `limit` away from it, next to a stretch of mixed samples.

    All times lie on a grid that `span` and the restarts share, so window ends, restarts and samples often coincide.
    """
    step = rng.choice([1, 1, 2, 5, 10, 60])
    span = step * rng.randint(3, 6)
    limit = rng.choice([rng.randint(3, 12), rng.randint(3, 12), rng.randint(20, 60)])
    base = rng.choice([0, 0, rng.randint(1, 4), -rng.randint(1, 4), rng.randint(15, 60), -rng.randint(15, 60)])
    min_samples, max_missing = rng.choice([1, 2, 2, 3, 3, 4]), rng.choice([0, 1, 1, 2, 3])
    known = max(rng.choice([2, 2, 3, 4, 4]), min_samples - max_missing)
    nulls = max(rng.randint(0, max_missing), min_samples - known)
    trim_over = rng.choice([known, known, known + 1, max(2, known - 1), rng.randint(2, 6)])

    start = step * rng.choice([0, rng.randint(1, 20), rng.randint(1, 20), rng.randint(1000, 100_000)])
    restarts = set()
    stretches = [_measured, _mixed]
    if rng.random() < 0.4:
        stretches.reverse()
    samples = []
    for stretch in stretches:
        if samples:
            end = max(sample["time"] for sample in samples)
            if rng.random() < 0.7:
                start = end + step * rng.randint(1, 2)
                restarts.add(start)
            else:
                start = end + span + step
        samples += stretch(rng, start, step, span, limit, base, known, nulls)

    first, last = min(s["time"] for s in samples), max(s["time"] for s in samples)
    for _ in range(rng.choice([0, 0, 1, 1, 2])):
        restarts.add(rng.randrange(first, last + step + 1, step))
    restarts = list(restarts)
    rng.shuffle(restarts)
    order = rng.random()
    if order < 0.5:
        rng.shuffle(samples)
    elif order < 0.65:
        samples.reverse()
    return {"samples": samples, "restarts": restarts, "span": span, "min_samples": min_samples,
            "max_missing": max_missing, "trim_over": trim_over, "limit": limit}


def _measured(rng, start, step, span, limit, base, known, nulls):
    """Values around `base`, then samples of one time on both sides of it, then a few later ones."""
    spread = rng.randint(0, (limit - 1) // 4)
    values = []
    while len(values) + 1 < known:
        values += [base + spread, base - spread]
    if len(values) < known:
        values.append(base)
    if known % 2 == 0 and rng.random() < 0.6:
        away = known // 2 if base > 0 or base == 0 and rng.random() < 0.5 else -(known // 2)
        values[rng.randrange(known)] += away
    values += [None] * nulls
    rng.shuffle(values)
    steps = span // step
    samples = [_sample(start, values[0])]
    samples += [_sample(start + step * rng.randrange(steps), value) for value in values[1:]]
    now = start + span
    twins = [base - limit, base + limit]
    twins += rng.sample([None, base + limit - 1, base - limit + 1, base, base + limit], rng.randint(0, 2))
    rng.shuffle(twins)
    samples += [_sample(now, value) for value in twins]
    for _ in range(rng.randint(1, 3)):
        now += step * rng.randint(0 if now > start + span else 1, 2)
        samples.append(_sample(now, _value(rng, base, limit)))
    return samples


def _mixed(rng, start, step, span, limit, base, known, nulls):
    now, samples = start, []
    for _ in range(rng.randint(7, 13)):
        samples.append(_sample(now, _value(rng, base, limit)))
        now += step * rng.choice([0, 0, 1, 1, 1, 2])
    return samples


def _value(rng, base, limit):
    roll = rng.random()
    if roll < 0.12:
        return None
    if roll < 0.28:
        return base + rng.choice([-1, 1]) * (limit + rng.randint(-1, 6))
    reach = max(1, limit // 2)
    return base + rng.randint(-reach, reach)


def _tiny(rng):
    """No samples, only missing ones, or just a few."""
    times = [rng.randint(0, 4) for _ in range(rng.randint(0, 4))]
    empty = rng.random() < 0.4
    return {"samples": [_sample(time, None if empty else rng.randint(-2, 2)) for time in times],
            "restarts": rng.sample(range(5), rng.randint(0, 2)), "span": rng.randint(1, 4), "min_samples": 1,
            "max_missing": rng.randint(0, 2), "trim_over": 2, "limit": rng.randint(1, 3)}


def _large(rng):
    """Many samples, or the largest times and values."""
    count, step = rng.choice([50, 80, 200]), rng.choice([1, 7, 3600])
    span = step * rng.randint(5, 40)
    top = rng.choice([30, 1000, 1_000_000])
    first = rng.choice([0, LAST - step * count])
    times = [first + step * rng.randint(0, count) for _ in range(count)]
    return {"samples": [_sample(time, None if rng.random() < 0.1 else rng.randint(-top, top)) for time in times],
            "restarts": rng.sample(sorted(set(times)), rng.randint(0, 20)), "span": span,
            "min_samples": rng.randint(1, 8), "max_missing": rng.randint(1, 20), "trim_over": rng.randint(2, 20),
            "limit": rng.randint(top // 2, top)}


def _sample(time, value):
    return {"time": time, "value": value}
