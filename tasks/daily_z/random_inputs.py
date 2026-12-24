"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at day edges, gaps or equal totals, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    start = date(2024, 1, 1) + timedelta(days=rng.randint(0, 365))
    first = start + timedelta(days=rng.randint(0, 20))
    last = first + timedelta(days=rng.randint(0, 10))
    return {
        "events": [
            {"at": _at(rng, start + timedelta(days=rng.randint(0, 30))), "value": rng.randint(-100, 100)}
            for _ in range(rng.randint(0, 50))
        ],
        "first_day": first.isoformat(),
        "last_day": last.isoformat(),
        "lookback": rng.randint(2, 10),
    }


def _at(rng, day):
    time = f"{rng.randint(0, 23):02}:{rng.randint(0, 59):02}:{rng.randint(0, 59):02}"
    offset = rng.choice(["Z", f"+{rng.randint(0, 13):02}:{rng.choice([0, 30]):02}", f"-{rng.randint(0, 11):02}:00"])
    return f"{day.isoformat()}T{time}{offset}"
