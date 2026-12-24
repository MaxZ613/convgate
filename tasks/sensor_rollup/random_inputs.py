"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at interval ends, resends or long gaps, on purpose. Don't tune it to catch more.
"""


def generate(rng):
    """One input. `rng` is a random.Random."""
    start = rng.randint(0, 100_000)
    width = rng.randint(10, 600)
    count = rng.randint(1, 20)
    alarm_off = rng.randint(0, 100)
    return {
        "readings": [_reading(rng, start, start + width * count) for _ in range(rng.randint(0, 50))],
        "start": start,
        "width": width,
        "count": count,
        "max_fill": rng.randint(0, 5),
        "percentile": rng.randint(1, 100),
        "alarm_on": rng.randint(alarm_off, 100),
        "alarm_off": alarm_off,
    }


def _reading(rng, first, last):
    time = rng.randint(first, last)
    return {
        "time": time,
        "received": time + rng.randint(0, 300),
        "value": rng.randint(-20, 120),
        "suspect": rng.random() < 0.1,
    }
