"""Inputs with week edges, day edges, equal times, mixed offsets, gaps between cohorts and users who end early."""
from datetime import datetime, timedelta

DAY = 86400
OFFSETS = ["+00:00", "+01:00", "+02:00", "+05:30", "+05:45", "+08:00", "+09:00", "+10:00", "+11:00",
           "-00:30", "-01:00", "-03:30", "-04:00", "-05:00", "-07:00", "-08:00", "-09:30"]
FAR_OFFSETS = ["+14:00", "+13:00", "-11:00", "-12:00"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    days = _days(rng)
    activity = rng.sample(["open", "purchase", "play"], rng.choice([1, 2, 2, 3]))
    closing = rng.sample(["close", "delete_account"], rng.choice([1, 2, 2]))
    other = ["email", "Open", "close_tab"]
    if rng.random() < 0.04:
        activity, other = [], other + activity
    elif rng.random() < 0.06:
        closing, other = [], other + closing

    sunday = _sunday(rng)
    weeks = [0, 0, 0, 0, 1, rng.choice([3, 4])]
    length = rng.randint(29, 44) + (rng.choice(days) if rng.random() < 0.4 else 0)
    until = sunday + timedelta(days=length, seconds=rng.choice([0, 0, rng.randrange(DAY)]))
    size = rng.randint(30, 60) if rng.random() < 0.06 else rng.randint(8, 15)

    users, events = [], []
    for n in rng.sample(range(1, size + 1), size):
        user = {"id": f"u{n}", "utc_offset": _offset(rng)}
        users.append(user)

        def add(kinds, at):
            events.append({"user": user["id"], "type": rng.choice(kinds or other), "at": _write(rng, at)})

        if rng.random() < 0.15:
            _outside(rng, add, activity, closing, other, sunday, until)
        else:
            week = sunday + timedelta(weeks=rng.choice(weeks))
            _member(rng, add, activity, closing, other, days, week - _size(user["utc_offset"]), until)
    rng.shuffle(events)
    return {"observed_until": _write(rng, until), "activity_types": activity, "closing_types": closing,
            "days": days, "users": users, "events": events}


def _days(rng):
    days = set(rng.sample(range(1, 15), rng.randint(1, 3)))
    if rng.random() < 0.8:
        days.add(0)
    if rng.random() < 0.3:
        days.add(max(days) + 1)
    if rng.random() < 0.2:
        days.add(rng.choice([28, 30, 60, 90, 100]))
    return sorted(days)


def _sunday(rng):
    """A Sunday, often shortly before a new year, a leap day or a change of clocks."""
    year = rng.randint(2019, 2030) if rng.random() < 0.8 else rng.randint(2002, 2096)
    month, day = rng.choice([(12, 20), (2, 20), (3, 5), (10, 25), (rng.randint(1, 12), rng.randint(1, 28))])
    first = datetime(year, month, day)
    return first + timedelta(days=6 - first.weekday())


def _member(rng, add, activity, closing, other, days, week, until):
    """A user who starts in the week that begins at the UTC time `week`, or so that a day ends close to `until`."""
    focus = rng.choice(days)
    whole = (focus + 1) * DAY
    short = rng.choice([0, 0, 0, 1, rng.randrange(1, DAY), rng.randrange(1, DAY)])
    way = rng.random()
    start = week + timedelta(seconds=rng.choice(
        [0, 0, rng.randrange(1, 14400), 7 * DAY - 1, 7 * DAY - 1, 7 * DAY - rng.randrange(1, 14400), rng.randrange(7 * DAY)]))
    end = until
    if way < 0.3:
        start = until - timedelta(seconds=whole - short)
    elif way < 0.75 and closing:
        end = start + timedelta(seconds=max(whole - short, 1))
        add(closing, end)
        if rng.random() < 0.4:
            add(closing, end + timedelta(seconds=rng.randrange(1, 9 * DAY)))
    add(activity, start)
    if rng.random() < 0.2:
        add(activity, start)

    def visit(day, second):
        add(activity, start + timedelta(days=day, seconds=second))

    if short and rng.random() < 0.7:
        visit(focus, rng.randrange(DAY - short))
    for _ in range(rng.choice([0, 1, 1, 2])):
        day = rng.choice(days)
        second = rng.choice([0, 0, DAY - 1, DAY - 1, DAY, rng.randrange(1, DAY)])
        for _ in range(rng.choice([1, 1, 1, 2])):
            visit(day, second)
    if rng.random() < 0.3:
        add(other, start - timedelta(seconds=rng.randrange(1, 9 * DAY)))
    if rng.random() < 0.3:
        add(other, start + timedelta(days=rng.choice(days), seconds=rng.randrange(DAY)))
    if rng.random() < 0.3:
        add(activity, end + timedelta(seconds=rng.choice([0, rng.randrange(3 * DAY)])))


def _outside(rng, add, activity, closing, other, sunday, until):
    """A user with events, or none, but without activity that counts."""
    at = sunday + timedelta(seconds=rng.randrange(-14 * DAY, 28 * DAY))
    way = rng.randrange(5)
    if way == 0:
        add(other, at)
    elif way == 1:
        add(activity, until)
    elif way == 2:
        add(activity, until + timedelta(seconds=rng.randrange(1, 9 * DAY)))
    elif way == 3 and closing:
        add(closing, at)
        add(activity, at)
        add(activity, at + timedelta(seconds=rng.randrange(1, 3 * DAY)))


def _offset(rng):
    return rng.choice(FAR_OFFSETS if rng.random() < 0.08 else OFFSETS)


def _size(offset):
    size = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    return -size if offset[0] == "-" else size


def _write(rng, at):
    offset = _offset(rng)
    return (at + _size(offset)).isoformat() + offset
