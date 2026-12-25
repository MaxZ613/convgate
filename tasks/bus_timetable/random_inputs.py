"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at midnight, the ends of the board or special days, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    today = date(2001, 1, 1) + timedelta(rng.randrange(35_000))
    calendars = [_calendar(rng, name, today) for name in ["work", "rest", "extra"][: rng.randint(1, 3)]]
    trips = [_trip(rng, name, calendars) for name in "abcdefghijkl"[: rng.randint(1, 12)]]
    exceptions = {(rng.choice(calendars)["id"], _near(rng, today)): rng.random() < 0.5 for _ in range(rng.randint(0, 5))}
    updates = {(rng.choice(trips)["id"], _near(rng, today, 1)): _delay(rng) for _ in range(rng.randint(0, 10))}
    return {
        "calendars": calendars,
        "exceptions": [{"calendar": name, "day": day, "runs": runs} for (name, day), runs in exceptions.items()],
        "holidays": sorted({_near(rng, today) for _ in range(rng.randint(0, 3))}),
        "trips": trips,
        "updates": [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()],
        "now": f"{today} {_clock(rng.randrange(1440))}",
        "within": rng.randint(10, 240),
        "per_line": rng.randint(1, 6),
    }


def _near(rng, today, days=7):
    return str(today + timedelta(rng.randint(-days, days)))


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _delay(rng):
    return None if rng.random() < 0.2 else rng.randint(-10, 40)


def _calendar(rng, name, today):
    return {
        "id": name,
        "weekdays": [day for day in WEEKDAYS if rng.random() < 0.7],
        "from": str(today - timedelta(rng.randint(0, 150))),
        "to": str(today + timedelta(rng.randint(0, 150))),
    }


def _trip(rng, name, calendars):
    first, last = sorted(rng.randrange(1800) for _ in range(2))
    return {
        "id": name,
        "line": rng.randint(1, 8),
        "calendar": rng.choice(calendars)["id"],
        "first": _clock(first),
        "last": _clock(last),
        "every": rng.randint(5, 90),
    }
