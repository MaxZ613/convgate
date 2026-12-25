"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges, where day N is one of `days`:
- a return at the moment day N begins, and one second before it
- a return in the last second of day N, and one second after it
- a second activity event at the time of the start
- day 0 without a return
- observation that ends exactly when day N ends, and one second before that
- the same two when a closing event ends the observation
- a return on day N of a user who is not observed on the whole of it
- an activity event at the end of observation, and one after it
- a closing event at the time of the first activity, or before it
- a closing event at observed_until or after it
- two closing events
- a start in the first second of a Sunday in the user's offset, and one in the last second of a Saturday
- a start whose week differs between the user's offset, UTC and the offset it was written with
- events of a type in neither list, before the start and on day N
- no activity types, and no closing types
- a week without users between two cohorts
- a user without events, and a user without activity
- no events
- a rate that is not a whole number
- a day on which nobody in a cohort is observed
- day 100, and 20 entries in days
- two equal events
- offsets of +14:00 and -12:00
- a cohort whose week spans a new year
"""
from datetime import datetime, timedelta

DAY, SECOND = timedelta(days=1), timedelta(seconds=1)
OFFSETS = [0, 60, -300, 840, -720, 330, 345, -210, -570, 540]


def generate(rng):
    """One input. `rng` is a random.Random."""
    days = rng.choice([[0], [1], [0, 1], [0, 1, 7], [1, 2, 3], [0, 7, 14, 30], [0, 100], list(range(20))])
    sunday = rng.choice([datetime(rng.randint(2002, 2096), 12, 31), datetime(2024, 3, 3), datetime(2024, 9, 8)])
    sunday -= DAY * ((sunday.weekday() + 1) % 7)
    users = [{"id": f"u{n}", "utc_offset": _offset(rng.choice(OFFSETS))} for n in range(1, rng.choice([1, 2, 3, 3, 4, 6, 7, 40]) + 1)]
    rng.shuffle(users)
    weeks = rng.choice([[0], [0], [0, 0, 1], [0, 3], [0, 0, 1, 4]])

    starts, events = {}, []
    for user in users:
        local = sunday + DAY * 7 * rng.choice(weeks)
        local += rng.choice([timedelta(), timedelta(), DAY * 7 - SECOND, DAY * 7 - SECOND, SECOND * rng.randrange(7 * 86400)])
        starts[user["id"]] = local - _minutes(user["utc_offset"])
    first = rng.choice(list(starts.values()))
    until = first + DAY * (rng.choice(days) + 1) + rng.choice([timedelta(), timedelta(), -SECOND, SECOND, DAY * 40])

    for name, start in starts.items():
        kind = rng.random()
        if kind < 0.06:
            continue
        if kind > 0.1:
            events += [(name, rng.choice(["open", "buy"]), at) for at in _activity(rng, start, days)]
        if kind < 0.1 or rng.random() < 0.3:  # a type in neither list
            events += [(name, "email", start + rng.choice([-DAY * 7, DAY * rng.choice(days) + SECOND])) for _ in range(2)]
        if rng.random() < 0.35:
            close = start + DAY * (rng.choice(days) + 1) + rng.choice([timedelta(), timedelta(), -SECOND, SECOND])
            close = rng.choice([close, close, close, start, start - SECOND, until, until + DAY])
            events.append((name, "close", close))
            if rng.random() < 0.4:
                events.append((name, rng.choice(["close", "ban"]), close + DAY * rng.choice([1, -1])))
            if rng.random() < 0.4:
                events.append((name, "open", close + SECOND * rng.choice([0, 0, 1])))
        if rng.random() < 0.15:
            events.append((name, "open", until + SECOND * rng.choice([0, 0, 1])))
    if rng.random() < 0.04:
        events = []

    written = [{"user": name, "type": kind, "at": _write(rng, at)} for name, kind, at in events[:1000]]
    if written and rng.random() < 0.3:
        written.append(dict(rng.choice(written)))
    rng.shuffle(written)
    return {
        "observed_until": _write(rng, until),
        "activity_types": [] if rng.random() < 0.05 else ["open", "buy"],
        "closing_types": [] if rng.random() < 0.08 else ["close", "ban"],
        "days": days,
        "users": users,
        "events": written[:1000],
    }


def _activity(rng, start, days):
    """The start of one user and some returns, most of them at the very ends of a day N."""
    times = [start]
    if rng.random() < 0.15:
        times.append(start)
    for day in rng.sample(days, min(len(days), rng.randint(0, 3))):
        begin = start + DAY * day
        moments = [begin, begin - SECOND, begin + DAY - SECOND, begin + DAY, begin + SECOND * rng.randrange(1, 86400)]
        times += [at for at in rng.sample(moments, rng.choice([1, 1, 2])) if at > start]
    return times


def _offset(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _minutes(offset):
    size = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    return -size if offset[0] == "-" else size


def _write(rng, utc):
    minutes = rng.choice(OFFSETS)
    return (utc + timedelta(minutes=minutes)).isoformat() + _offset(minutes)
