"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at touching reports, month ends or exact limits, on purpose. Don't tune it to catch more.
"""
from datetime import datetime, timedelta

PROBES = ["paris", "tokyo", "denver", "lima"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    year, month, months = rng.randint(2020, 2026), rng.randint(1, 12), rng.randint(1, 3)
    first = datetime(year, month, 1)
    length = months * 30 * 1440
    return {
        "first_month": f"{year}-{month:02}",
        "months": months,
        "reports": [_report(rng, first, length) for _ in range(rng.randint(0, 40))],
        "quorum": rng.randint(1, 3),
        "join_gap": rng.randint(0, 120),
        "min_length": rng.randint(0, 120),
        "maintenance": [_window(rng, first, length) for _ in range(rng.randint(0, 6))],
        "notice": rng.randint(0, 72),
        "allowance": rng.randint(0, 1000),
    }


def _text(time):
    return time.strftime("%Y-%m-%d %H:%M")


def _report(rng, first, length):
    start = first + timedelta(minutes=rng.randint(0, length))
    end = start + timedelta(minutes=rng.randint(0, 2880))
    return {"probe": rng.choice(PROBES), "start": _text(start), "end": _text(end)}


def _window(rng, first, length):
    start = first + timedelta(minutes=rng.randint(0, length))
    end = start + timedelta(minutes=rng.randint(1, 600))
    announced = start - timedelta(minutes=rng.randint(0, 7200))
    return {"start": _text(start), "end": _text(end), "announced": _text(announced)}
