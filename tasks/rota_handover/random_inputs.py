"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at midnight, crowded days off or touching covers, on purpose. Don't tune it to catch more.
"""
from datetime import datetime, timedelta

NAMES = ("ana", "ben", "cleo", "dan", "eva", "finn", "gina", "hugo")


def generate(rng):
    """One input. `rng` is a random.Random."""
    people = rng.sample(NAMES, rng.randint(2, 8))
    turn_days, turns = rng.randint(1, 7), rng.randint(1, 12)
    first = datetime(2024, 1, 1) + timedelta(days=rng.randint(0, 700))
    start = first + timedelta(hours=rng.randint(0, 23), minutes=rng.choice([0, 15, 30, 45]))
    minutes = turn_days * turns * 1440
    off = {(rng.choice(people), rng.randint(0, turn_days * turns)) for _ in range(rng.randint(0, 10))}
    swaps = [rng.sample(range(1, turns + 1), 2) for _ in range(rng.randint(0, 3))] if turns > 1 else []
    return {
        "people": people,
        "first_day": first.date().isoformat(),
        "handover": start.strftime("%H:%M"),
        "turn_days": turn_days,
        "turns": turns,
        "days_off": [
            {"person": person, "date": (first + timedelta(days=day)).date().isoformat()} for person, day in sorted(off)
        ],
        "swaps": swaps,
        "covers": [{"person": rng.choice(people)} | _period(rng, start, minutes) for _ in range(rng.randint(0, 4))],
        "report": _period(rng, start, minutes),
    }


def _period(rng, start, minutes):
    a, b = sorted(rng.sample(range(minutes + 1), 2))
    return {
        "start": (start + timedelta(minutes=a)).isoformat(timespec="minutes"),
        "end": (start + timedelta(minutes=b)).isoformat(timespec="minutes"),
    }
