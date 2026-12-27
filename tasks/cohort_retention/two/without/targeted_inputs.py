"""Inputs with users near the edges that spec.md names: ends of observation, days, weeks, and equal times."""
from datetime import datetime, timedelta

DAY = timedelta(days=1)
SECOND = timedelta(seconds=1)
SUNDAYS = [datetime(2024, 3, 10), datetime(2024, 11, 3), datetime(2024, 12, 29), datetime(2023, 1, 1), datetime(2024, 3, 3)]
OFFSETS = [-720, -570, -480, -300, -210, -30, 0, 60, 330, 345, 540, 780, 840]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    sunday = rng.choice(SUNDAYS) + timedelta(weeks=rng.choice([0, 0, 0, rng.randint(-60, 60)]))
    until = sunday + rng.randint(9, 24) * DAY + timedelta(seconds=rng.choice([0, rng.randrange(86400)]))
    activity = rng.sample(["open", "purchase", "login"], rng.randint(1, 3))
    closing = rng.sample(["close", "delete_account"], rng.choice([0, 1, 1, 2, 2]))
    if rng.random() < 0.02:
        activity = []
    others = ["email", "Open", "opened", "clos"]
    days = _days(rng)

    size = rng.random()
    crowd = size > 0.93
    count = rng.randint(1, 3) if size < 0.12 else rng.randint(20, 40) if crowd else rng.randint(5, 12)
    weeks = [sunday + timedelta(weeks=n) for n in rng.sample(range(-3, 2), 1 if crowd else rng.randint(1, 3))]
    users, events = [], []
    for n in range(1, count + 1):
        offset = _offset(rng)
        users.append({"id": f"u{n}", "utc_offset": _text(offset)})
        for kinds, at in _history(rng, offset, until, weeks, days, activity, closing, others):
            if kinds:
                events.append({"user": f"u{n}", "type": rng.choice(kinds), "at": _write(at, _offset(rng))})
    rng.shuffle(users)
    rng.shuffle(events)
    return {"observed_until": _write(until, _offset(rng)), "activity_types": activity, "closing_types": closing,
            "days": days, "users": users, "events": events}


def _days(rng):
    n = rng.choice([1, 2, 3, 5, 6, 7, 13])
    days = {n}
    for day, chance in ((0, 0.75), (1, 0.4), (n + 1, 0.6), (n + 2, 0.15), (rng.randint(14, 40), 0.25), (100, 0.04)):
        if rng.random() < chance:
            days.add(day)
    return sorted(days)


def _history(rng, offset, until, weeks, days, activity, closing, others):
    """The events of one user as (types to choose from, UTC time)."""
    kind = rng.random()
    if kind < 0.05:
        return []
    near = [day for day in days if day < 20]
    day = rng.choice(near)
    if kind < 0.1:
        return [(others, until - rng.randint(1, 20) * DAY)]
    if kind < 0.4:
        start = until - (day + 1) * DAY + _jitter(rng)
    else:
        place = rng.choice([0, 0, 604799, 604799, 43200, rng.randrange(604800), rng.randrange(604800)])
        start = rng.choice(weeks) + timedelta(seconds=place, minutes=-offset)

    history, end = [(activity, start)], until
    if closing and rng.random() < 0.5:
        end = start + (day + 1) * DAY + _jitter(rng)
        if rng.random() < 0.12:
            end = start - rng.choice([0, 1, 7200]) * SECOND
        history.append((closing, end))
        if rng.random() < 0.3:
            history.append((closing, end + rng.choice([DAY, 3 * DAY, 9 * DAY])))
    if rng.random() < 0.2:
        history.append((activity, start))
    for _ in range(rng.choice([0, 1, 1, 2, 3])):
        begins = start + rng.choice([day, *near, day + 1]) * DAY
        at = begins + rng.choice([0, 0, -1, 1, 86399, 86400, rng.randrange(86400), rng.randrange(86400)]) * SECOND
        history.append((activity, max(at, start)))
    if rng.random() < 0.25:
        history.append((activity, min(end, until)))
    if rng.random() < 0.2:
        history.append((activity, end + rng.randint(1, 200000) * SECOND))
    if rng.random() < 0.2:
        history.append((others, start - rng.choice([1, 90000, 700000]) * SECOND))
    if rng.random() < 0.2:
        history.append((others, start + rng.choice(near) * DAY + 5 * SECOND))
    return history


def _jitter(rng):
    return rng.choice([0, 0, 0, -1, 1, rng.randint(-20000, 20000)]) * SECOND


def _offset(rng):
    return rng.choice([rng.choice(OFFSETS), rng.randrange(-720, 841, 15)])


def _text(offset):
    return f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"


def _write(at, offset):
    return (at + timedelta(minutes=offset)).isoformat() + _text(offset)
