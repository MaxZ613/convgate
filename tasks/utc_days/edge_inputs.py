"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges:
- an event in the first second of first_day in UTC, and one in the second before it
- an event in the last second of last_day in UTC, and one in the second after it
- events on both sides of a midnight inside the range
- a local date after the UTC date (offset above 0), and one before it (offset below 0)
- a local date in the range when the UTC date is not, and the other way round
- an offset of zero written Z, +00:00 and -00:00
- a negative offset with minutes, and one of less than an hour, such as -00:30
- offsets of +14:00 and -14:00
- offsets whose minutes are not 00 or 30, up to 59
- one day only
- no events
- a day without events between days with some
- a day whose events add up to 0
- a day with a negative total
- 29 February in the range, in 2000 too
- the end of February in a year without a leap day, 1900 and 2100 among them
- a range across a new year
- the first and last dates allowed, 1900-01-01 and 2100-12-31
- 400 days of output
- two equal events, which both count
- values near 2^53
"""
from datetime import datetime, timedelta

DAY, HOUR, SECOND = timedelta(days=1), timedelta(hours=1), timedelta(seconds=1)
FIRST, LAST = datetime(1900, 1, 1), datetime(2100, 12, 31)
OFFSETS = [0, 0, 0, 60, -60, 840, -840, 839, -839, 330, 345, -210, -570, 30, -30, 1, -1, 59, -59, -119]


def generate(rng):
    """One input. `rng` is a random.Random."""
    first, last = _range(rng)
    data = {"events": [], "first_day": first.date().isoformat(), "last_day": last.date().isoformat()}
    if rng.random() < 0.05:
        return data

    end = last + DAY
    moments = [t for t in (first - SECOND, first, end - SECOND, end) for _ in range(2) if rng.random() < 0.5]
    for _ in range(rng.randint(0, 3)):
        midnight = first + DAY * rng.randint(0, (last - first).days)
        moments += [midnight - SECOND, midnight]
    for _ in range(rng.choice([0, 2, 4, 4, 80])):
        t = first + SECOND * rng.randint(-86400, (end - first).days * 86400 + 86399)
        moments.append(min(max(t, FIRST - 14 * HOUR), LAST + 38 * HOUR - SECOND))

    events = [{"at": _write(rng, t), "value": rng.randint(-20, 20)} for t in moments]
    if rng.random() < 0.3:  # a day that adds up to 0
        day = first + DAY * rng.randint(0, (last - first).days)
        value = rng.randint(1, 50)
        for part in value, -value:
            events.append({"at": _write(rng, day + SECOND * rng.randrange(86400)), "value": part})
    if events and rng.random() < 0.2:
        events.append(dict(rng.choice(events)))
    if rng.random() < 0.1:
        for value in 2**52 + 1, 2**51 + 1:
            events.append({"at": _write(rng, first + SECOND * rng.randrange(86400)), "value": value})
    rng.shuffle(events)
    data["events"] = events
    return data


def _range(rng):
    """The first and the last day, each as its midnight."""
    kind = rng.randrange(8)
    if kind == 0:  # the ends of what is allowed
        near = rng.choice([FIRST, LAST])
        days = timedelta(days=rng.randint(0, 3))
        return (near, near + days) if near == FIRST else (near - days, near)
    if kind == 1:  # as long as allowed
        first = datetime(rng.randint(1995, 2030), rng.randint(1, 12), rng.randint(1, 28))
        return first, first + DAY * rng.choice([399, 399, 398])
    if kind in (2, 3):  # around the end of February
        year = rng.choice([1900, 2100, 2000, 2000, 2024, 2023, 2028])
        middle = datetime(year, 3, 1)
    elif kind == 4:
        middle = datetime(rng.randint(1995, 2030), 1, 1)
    else:
        middle = datetime(rng.randint(1970, 2037), rng.randint(1, 12), rng.randint(1, 28))
    if rng.random() < 0.3:
        day = middle - DAY * rng.randint(0, 1)
        return day, day
    return middle - DAY * rng.randint(1, 3), middle + DAY * rng.randint(0, 3)


def _write(rng, utc):
    """A UTC time written with some offset that keeps the local date within the allowed ones."""
    minutes = rng.choice(OFFSETS)
    if not FIRST <= utc + timedelta(minutes=minutes) < LAST + DAY:
        minutes = 840 if utc < FIRST + DAY else -840
    local = (utc + timedelta(minutes=minutes)).isoformat()
    if minutes == 0:
        return local + rng.choice(["Z", "+00:00", "-00:00"])
    return f"{local}{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"
