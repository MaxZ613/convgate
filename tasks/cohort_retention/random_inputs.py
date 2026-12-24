"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at week edges, day edges or equal times, on purpose. Don't tune it to catch more.
"""
from datetime import datetime, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    first = datetime(2024, 1, 1) + timedelta(days=rng.randint(0, 365))
    length = rng.randint(14, 60)
    users = [{"id": f"u{n}", "utc_offset": _offset(rng)} for n in range(1, rng.randint(1, 12) + 1)]
    events = []
    for user in users:
        joined = rng.uniform(0, length)
        for _ in range(rng.randint(0, 10)):
            at = first + timedelta(seconds=round(rng.uniform(joined, length) * 86400))
            kind = rng.choice(["open", "open", "open", "purchase", "purchase", "email", "close"])
            events.append({"user": user["id"], "type": kind, "at": _write(rng, at)})
    rng.shuffle(events)
    return {
        "observed_until": _write(rng, first + timedelta(days=rng.randint(length - 7, length))),
        "activity_types": ["open", "purchase"],
        "closing_types": ["close"],
        "days": sorted(rng.sample(range(0, 15), rng.randint(1, 5))),
        "users": users,
        "events": events,
    }


def _offset(rng):
    return rng.choice([f"+{rng.randint(0, 13):02}:{rng.choice([0, 30]):02}", f"-{rng.randint(1, 11):02}:00"])


def _write(rng, at):
    return at.isoformat() + _offset(rng)
