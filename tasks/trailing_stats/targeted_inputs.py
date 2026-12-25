"""Inputs for trailing_stats: times on a coarse grid so that windows and restarts begin exactly at samples, many samples with
the same time or value, values around 0, and limits small enough to be hit exactly."""


def generate(rng):
    step = rng.choice([1, 2, 5, 10, 60])
    span = step * rng.choice([1, 2, 2, 3, 3, 4, 6])
    if rng.random() < 0.1 and step > 1:
        span += rng.choice([-1, 1])
    centre, spread = rng.choice([0, 0, -3, 5, -40, 1000]), rng.choice([1, 2, 3, 3, 5, 8])
    time = rng.choice([0, 1000, rng.randrange(10**6)])
    samples = []
    for _ in range(rng.choice([5, 8, 10, 12, 16])):
        for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
            value = centre + rng.randint(-spread, spread)
            if rng.random() < 0.08:
                value += rng.choice([-1, 1]) * rng.randint(3, 30)
            samples.append({"time": time, "value": None if rng.random() < 0.2 else value})
        time += step * rng.choice([1, 1, 1, 1, 2, 2, span // step + 1]) + (rng.random() < 0.05)
    times = sorted({sample["time"] for sample in samples})
    restarts = {rng.choice(times) + rng.choice([0, 0, 0, 1, -1]) for _ in range(rng.choice([0, 1, 1, 2, 3]))}
    rng.shuffle(samples)
    if rng.random() < 0.01:
        samples = []
    restarts = [restart for restart in restarts if restart >= 0]
    rng.shuffle(restarts)
    return {"samples": samples, "restarts": restarts, "span": span,
            "min_samples": rng.choice([1, 2, 2, 3, 3, 3, 4]), "max_missing": rng.choice([0, 1, 1, 1, 2, 2, 2, 3]),
            "trim_over": rng.choice([2, 2, 3, 4, 5, 8]), "limit": rng.choice([1, 2, 3, 3, 4, 5, 8, 20])}
