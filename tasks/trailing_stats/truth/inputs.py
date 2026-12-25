"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""

LAST = 2_000_000_000  # the largest time an input may hold
LIMIT = 1_000_000  # the largest value, in size


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _restarts, _restarts, _flags, _flags, _trims, _extreme])(rng)


def _input(rng, samples, restarts=(), **fields):
    rng.shuffle(samples)
    data = {
        "samples": samples, "restarts": list(restarts), "span": rng.randint(2, 12), "min_samples": rng.randint(1, 4),
        "max_missing": rng.randint(0, 3), "trim_over": rng.randint(2, 5), "limit": rng.randint(2, 6),
    }
    return data | fields


def _samples(rng, number, last, low, high, missing=0.15):
    return [
        {"time": rng.randint(0, last), "value": None if rng.random() < missing else rng.randint(low, high)}
        for _ in range(number)
    ]


def _mixed(rng):
    """A bit of everything, with many equal times and equal values."""
    low = rng.choice([-6, -3, 0])
    samples = _samples(rng, rng.randint(0, 18), rng.randint(5, 25), low, low + rng.randint(3, 8))
    return _input(rng, samples, rng.sample(range(26), rng.randint(0, 2)))


def _restarts(rng):
    """Samples at the time of a restart and just around it, in windows that reach further back."""
    restarts = rng.sample(range(2, 20), rng.randint(1, 3))
    samples = _samples(rng, rng.randint(3, 8), 24, -4, 4)
    for restart in restarts:
        for _ in range(rng.randint(1, 3)):
            samples.append({"time": restart + rng.choice([-1, 0, 0, 1]), "value": rng.randint(-4, 4)})
    return _input(rng, samples, restarts, span=rng.randint(4, 20), min_samples=rng.randint(1, 3))


def _flags(rng):
    """A steady level with outliers, some of them exactly at the limit, and few missing samples allowed."""
    level, limit = rng.randint(-20, 20), rng.randint(2, 8)
    samples, time = [], rng.randint(0, 5)
    for _ in range(rng.randint(5, 20)):
        away = rng.choice([0, 0, 0, 1, -1, limit, -limit, limit - 1, 2 * limit])
        samples.append({"time": time, "value": None if rng.random() < 0.1 else level + away})
        time += rng.choice([0, 1, 2, 3])
    return _input(rng, samples, limit=limit, span=rng.randint(4, 15), max_missing=rng.randint(0, 2))


def _trims(rng):
    """Windows with about `trim_over` values, spread wide, so that trimming moves the mean."""
    trim_over = rng.randint(2, 6)
    samples = _samples(rng, trim_over + rng.randint(1, 6), 15, -30, 30, missing=0.1)
    return _input(rng, samples, trim_over=trim_over, span=rng.randint(8, 20), limit=rng.randint(15, 60))


def _extreme(rng):
    """The biggest sizes and numbers the spec allows, and sometimes no samples at all."""
    first = rng.choice([0, LAST - 1000])
    samples = [
        {"time": first + rng.randint(0, 1000), "value": rng.choice([None, -LIMIT, LIMIT, rng.randint(-LIMIT, LIMIT)])}
        for _ in range(rng.choice([0, 1, 30, 200]))
    ]
    restarts = [first + offset for offset in rng.sample(range(1001), rng.choice([0, 1, 20]))]
    return _input(rng, samples, restarts, span=rng.choice([1, 100, LIMIT]), min_samples=rng.choice([1, 20, 200]),
                  max_missing=rng.choice([0, 10, 200]), trim_over=rng.choice([2, 20, 200]), limit=rng.choice([1, LIMIT]))
