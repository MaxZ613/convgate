"""Inputs that sit on the edges the spec names: weeks, days, the end of observation, equal times and offsets."""
from datetime import datetime, timedelta

DAY, SECOND = timedelta(days=1), timedelta(seconds=1)
OFFSETS = ["+00:00", "-00:30", "-03:30", "-05:00", "-08:00", "-11:00", "+01:00", "+05:30", "+05:45", "+09:00", "+13:00"]
EXTREMES = ["-12:00", "+14:00"]
SUNDAYS = [datetime(2024, 3, 10), datetime(2024, 11, 3), datetime(2023, 12, 31), datetime(2024, 2, 25),
           datetime(2026, 12, 27), datetime(2021, 3, 14), datetime(2019, 10, 27), datetime(2032, 12, 26)]
DAY_LISTS = [[0, 1], [0, 1, 2], [0, 1, 7], [1, 2, 3], [0, 2, 3, 7], [0, 1, 6, 7], [0, 6, 7, 8], [1, 7, 14], [0, 1, 7, 30]]


def generate(rng):
    if rng.random() < 0.06:
        return _large(rng)
    sunday = rng.choice(SUNDAYS) + timedelta(weeks=rng.choice([0, 0, 0, -1, rng.randint(-40, 40)]))
    days = rng.choice(DAY_LISTS)
    if rng.random() < 0.15:
        days = sorted(rng.sample(range(0, 25), rng.randint(1, 12)))
    elif rng.random() < 0.05:
        days = sorted(rng.sample(range(0, 101), 20))
    activity = rng.choice([["open"], ["open", "purchase"], ["purchase", "open", "login"]])
    closing = rng.choice([["close"], ["close"], ["close", "ban"], ["ban", "close"], []])
    if rng.random() < 0.02:
        activity = []
    kinds = activity or ["open"]

    offsets = rng.sample(OFFSETS, rng.randint(2, 4)) + ([rng.choice(EXTREMES)] if rng.random() < 0.15 else [])
    weeks = rng.choice([[0, 0, 0, 1], [0, 0, 2], [0, 0, 0, 3], [0, 1, 1, 4], [0]])
    count = rng.randint(4, 9)
    users, starts = [], []
    for n in range(count):
        offset = rng.choice(offsets)
        users.append({"id": f"u{n + 1}", "utc_offset": offset})
        starts.append(sunday + timedelta(weeks=rng.choice(weeks)) + _in_week(rng) - _size(offset))

    # observed_until often falls on a day edge of the user who started last
    until = max(starts) + (rng.choice(days) + 1) * DAY
    until += rng.choice([timedelta(0), timedelta(0), -SECOND, SECOND, timedelta(hours=rng.randint(1, 200))])

    events = []

    def add(user, kind, at):
        events.append({"user": user["id"], "type": kind, "at": _write(rng, at)})

    for user, start in zip(users, starts):
        end = until
        if closing and rng.random() < 0.55:
            n = rng.choice(days)
            end = start + rng.choice([(n + 1) * DAY, (n + 1) * DAY, (n + 1) * DAY - SECOND, (n + 1) * DAY + SECOND,
                                      n * DAY + timedelta(minutes=rng.randint(1, 1439)), timedelta(hours=5)])
            add(user, rng.choice(closing), end)
            if rng.random() < 0.5:  # a second closing event, later
                add(user, rng.choice(closing), end + timedelta(minutes=rng.randint(0, 6000)))
            end = min(end, until)
        kind = rng.choice(kinds)
        add(user, kind, start)
        if rng.random() < 0.2:  # another activity event at the very time of the start
            add(user, rng.choice(kinds), start)
        if rng.random() < 0.3:  # an event of no listed type before the start
            add(user, "email", start - timedelta(hours=rng.randint(1, 60)))
        for n in rng.sample(days, min(len(days), rng.randint(0, 2))):
            at = start + n * DAY + rng.choice([timedelta(0), DAY - SECOND, DAY, timedelta(seconds=rng.randint(1, 86399))])
            add(user, rng.choice(kinds), at)
            if rng.random() < 0.15:
                events.append(dict(events[-1]))
        if rng.random() < 0.3:  # around the end of observation
            add(user, rng.choice(kinds), end + rng.choice([-SECOND, timedelta(0), timedelta(hours=rng.randint(1, 48))]))
        if rng.random() < 0.15:
            add(user, "email", start + timedelta(hours=rng.randint(1, 100)))

    # users who are in no cohort
    for n in range(rng.choice([0, 1, 1, 2])):
        user = {"id": f"x{n + 1}", "utc_offset": rng.choice(offsets)}
        users.append(user)
        at = sunday + timedelta(days=rng.choice([-9, 2, 16]), hours=rng.randint(0, 23))
        what = rng.choice(["nothing", "email", "closed before", "closed then", "at the end"])
        if what == "email":
            add(user, "email", at)
        elif what == "at the end":
            add(user, rng.choice(kinds), until + rng.choice([timedelta(0), timedelta(days=8)]))
        elif what != "nothing" and closing:
            add(user, rng.choice(closing), at)
            add(user, rng.choice(kinds), at + (timedelta(hours=30) if what == "closed before" else timedelta(0)))
    rng.shuffle(users)
    rng.shuffle(events)
    return {"observed_until": _write(rng, until), "activity_types": activity, "closing_types": closing, "days": days,
            "users": users, "events": events}


def _large(rng):
    """One week with many users."""
    sunday, day = rng.choice(SUNDAYS), rng.choice([1, 2, 7])
    observed, retained = rng.choice([(40, 23), (50, 29), (rng.randint(20, 60), rng.randint(5, 19))])
    users, events = [], []
    for n in range(observed + 3):
        offset = rng.choice(OFFSETS)
        users.append({"id": f"u{n + 1}", "utc_offset": offset})
        start = sunday + _in_week(rng) - _size(offset)
        times = [("open", start)]
        if n < retained:
            times.append(("open", start + day * DAY + timedelta(seconds=rng.randint(0, 86399))))
        if n >= observed:
            times.append(("close", start + (day + 1) * DAY - SECOND))
        events += [{"user": f"u{n + 1}", "type": kind, "at": _write(rng, at)} for kind, at in times]
    rng.shuffle(users)
    rng.shuffle(events)
    return {"observed_until": _write(rng, sunday + timedelta(days=9 + day)), "activity_types": ["open"],
            "closing_types": ["close"], "days": [0, day], "users": users, "events": events}


def _in_week(rng):
    """Time since the week's Sunday began."""
    week = 7 * DAY
    return rng.choice([timedelta(0), week - SECOND, timedelta(minutes=rng.randint(0, 900)),
                       week - timedelta(minutes=rng.randint(1, 900)), DAY + timedelta(minutes=rng.randint(-600, 600)),
                       timedelta(seconds=rng.randint(0, 7 * 86400 - 1))])


def _size(offset):
    size = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    return -size if offset[0] == "-" else size


def _write(rng, at):
    offset = rng.choice(OFFSETS)
    return (at + _size(offset)).isoformat() + offset
