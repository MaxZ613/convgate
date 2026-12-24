"""The graders' random inputs: plain ranges, written from spec.md alone before any wrong solution existed.

Nothing here aims at midnight or at the ends of the day range, on purpose. Don't tune it to catch more.
"""
from datetime import date, datetime, timedelta


def _at(rng, start):
    """Any second of the 14 days from `start`, half the time with Z, else with an offset in half hours."""
    local = datetime(start.year, start.month, start.day) + timedelta(seconds=rng.randrange(14 * 86400))
    if rng.random() < 0.5:
        return local.isoformat() + "Z"
    offset = rng.randint(-28, 28) * 30
    return f"{local.isoformat()}{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"


def generate(rng):
    """One input. `rng` is a random.Random."""
    start = date(2020, 1, 1) + timedelta(days=rng.randrange(3650))
    first, last = sorted(rng.randrange(14) for _ in range(2))
    return {
        "events": [{"at": _at(rng, start), "value": rng.randint(-100, 100)} for _ in range(rng.randint(0, 20))],
        "first_day": (start + timedelta(days=first)).isoformat(),
        "last_day": (start + timedelta(days=last)).isoformat(),
    }
