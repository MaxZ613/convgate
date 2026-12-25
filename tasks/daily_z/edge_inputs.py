"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges, where d is a day that is asked for:
- an event in the first second of the earliest baseline day of d, and one in the second before it
- events in the last second before d and in the first second of d
- an event in the last second of last_day, and one in the second after it
- a local date that differs from the UTC date, for offsets above 0 and below 0
- offsets of +14:00 and -12:00, and negative ones with minutes
- a baseline with no total, exactly one, and exactly two
- a baseline of two or more equal totals, on a day with events
- equal baseline totals made of different events
- a day whose events add up to 0, as d and in a baseline
- a day without events between days that have a score
- a gap in a baseline, with an older total just out of reach
- an entry that is exactly 0
- totals before first_day in a baseline
- several events with the same at
- no events
- one day only
- lookback 2, and lookback 60
- 100 days
- a baseline across 29 February, and across a new year
"""
from datetime import datetime, timedelta

DAY, SECOND = timedelta(days=1), timedelta(seconds=1)
OFFSETS = [0, 0, 60, -60, 840, -720, 330, 345, -210, -570, -30, 1, -719]


def generate(rng):
    """One input. `rng` is a random.Random."""
    lookback = rng.choice([2, 2, 3, 3, 4, 7, 60])
    first = rng.choice([
        datetime(rng.choice([2000, 2023, 2024, 2028]), 3, 1),
        datetime(rng.randint(2001, 2098), 1, 1),
        datetime(rng.randint(2001, 2098), rng.randint(1, 12), rng.randint(1, 28)),
    ]) + DAY * rng.randint(0, 2)
    length = rng.choice([1, 1, 2, 4, 6, 8, 100])
    data = {
        "events": [],
        "first_day": first.date().isoformat(),
        "last_day": (first + DAY * (length - 1)).date().isoformat(),
        "lookback": lookback,
    }
    if rng.random() < 0.04:
        return data

    # One total per day, None for a day without events. Days -lookback - 1 to -1 come before first_day.
    window = min(lookback, 8)
    days = list(range(-window - 1, min(length, 12)))
    pattern = rng.choice(["mixed", "mixed", "equal", "sparse", "around the mean"])
    level = rng.choice([0, 5, -4])
    totals = {}
    for day in days:
        if pattern == "mixed":
            totals[day] = rng.choice([None, 0, rng.randint(-30, 30), rng.randint(-30, 30)])
        elif pattern == "equal":
            totals[day] = rng.choice([level, level, level, level, None, level + 1])
        elif pattern == "sparse":
            totals[day] = rng.choice([None, None, None, rng.randint(-30, 30)])
        else:
            totals[day] = level + rng.choice([-2, 0, 0, 2])
    if lookback == 60 and rng.random() < 0.7:  # the far end of a long baseline
        totals |= {-60: rng.randint(-30, 30), -61: 40}

    events = []
    for day, total in totals.items():
        if total is not None:
            midnight = first + DAY * day
            values = [rng.randint(-20, 20) for _ in range(rng.choice([0, 0, 1, 2]))]
            values.append(total - sum(values))
            events += [{"at": _write(rng, _moment(rng, midnight)), "value": value} for value in values]
            if rng.random() < 0.15:  # the same time again, and the total stays as it is
                at, value = events[-1]["at"], rng.randint(1, 9)
                events += [{"at": at, "value": value}, {"at": at, "value": -value}]
    if rng.random() < 0.4:  # just after the last day
        events.append({"at": _write(rng, first + DAY * length), "value": 77})
    if rng.random() < 0.3:  # just before it ends
        events.append({"at": _write(rng, first + DAY * length - SECOND), "value": rng.randint(-9, 9)})
    data["events"] = events[-100:]
    rng.shuffle(data["events"])
    return data


def _moment(rng, midnight):
    """A second of the day that begins at `midnight`, mostly its first or its last."""
    return midnight + SECOND * rng.choice([0, 0, 86399, 86399, rng.randrange(86400)])


def _write(rng, utc):
    minutes = rng.choice(OFFSETS)
    local = (utc + timedelta(minutes=minutes)).isoformat()
    if minutes == 0:
        return local + rng.choice(["Z", "+00:00", "-00:00"])
    return f"{local}{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"
