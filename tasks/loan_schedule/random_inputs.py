"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at month ends, rounding halves or extra payments on a payment date, on purpose. Don't tune it to catch
more.
"""
from datetime import date, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    start = date(2024, 1, 1) + timedelta(days=rng.randint(0, 365))
    every, count = rng.choice([1, 1, 3, 6]), rng.randint(2, 24)
    length = every * count * 30

    def day():
        return (start + timedelta(days=rng.randint(1, length))).isoformat()

    return {
        "principal": rng.randint(1000, 100000) * 100,
        "rate": rng.randint(100, 1200),
        "start": start.isoformat(),
        "first_due": (start + timedelta(days=rng.randint(10, 60))).isoformat(),
        "every": every,
        "count": count,
        "holidays": sorted({day() for _ in range(rng.randint(0, 8))}),
        "extras": [{"date": day(), "amount": rng.randint(100, 5000) * 100} for _ in range(rng.randint(0, 3))],
    }
