"""Small inputs with many equal times, equal values, window ends and restarts on sample times."""


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    kind = rng.random()
    count = rng.randint(0, 3) if kind < 0.03 else rng.randint(9, 20) if kind < 0.85 else rng.randint(21, 45)
    step = rng.choice([1, 5, 10, 10, 60])
    start = rng.choice([0, 100, 1000, 1_700_000_000])
    slots = max(4, count * 2 // 3)
    spread = rng.choice([3, 6, 12])
    centre = rng.choice([0, 0, 2, -2, spread, -spread, 50, -50])
    calm = rng.random() < 0.45
    limit = rng.randint(3 * spread, 5 * spread) if calm else rng.randint(max(2, spread // 2), spread + 2)
    gaps = rng.choice([0.08, 0.15, 0.3])

    samples = []
    for _ in range(count):
        time = start + step * rng.randint(1, slots)
        if rng.random() < 0.1:
            time += rng.choice([-1, 1])
        value = centre + rng.randint(-spread, spread)
        if rng.random() < 0.1:
            value += rng.choice([-1, 1]) * (limit + rng.randint(0, spread))
        samples.append({"time": time, "value": None if rng.random() < gaps else value})

    restarts = set()
    if samples and rng.random() < 0.65:
        for _ in range(rng.randint(1, 3)):
            restarts.add(max(0, rng.choice(samples)["time"] + rng.choice([0, 0, 0, 1, -1])))
    restarts = sorted(restarts)
    rng.shuffle(restarts)
    return {
        "samples": samples,
        "restarts": restarts,
        "span": step * rng.randint(2, 6),
        "min_samples": rng.choice([1, 2, 2, 3, 4]),
        "max_missing": rng.choice([0, 1, 1, 2, 3]),
        "trim_over": rng.choice([2, 3, 3, 4, 5]),
        "limit": limit,
    }
