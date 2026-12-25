"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at window ends, equal times or halves, on purpose. Don't tune it to catch more.
"""


def generate(rng):
    """One input. `rng` is a random.Random."""
    return {
        "samples": [_sample(rng) for _ in range(rng.randint(0, 40))],
        "restarts": rng.sample(range(1001), rng.randint(0, 3)),
        "span": rng.randint(10, 500),
        "min_samples": rng.randint(1, 5),
        "max_missing": rng.randint(0, 5),
        "trim_over": rng.randint(2, 10),
        "limit": rng.randint(1, 100),
    }


def _sample(rng):
    return {"time": rng.randint(0, 1000), "value": None if rng.random() < 0.1 else rng.randint(-50, 100)}
