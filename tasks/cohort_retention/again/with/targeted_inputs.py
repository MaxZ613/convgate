"""Inputs with times on and next to the edges that spec.md names: week, day, start and end of observation."""
from datetime import datetime, timedelta

DAY = timedelta(days=1)
SECOND = timedelta(seconds=1)
ACTIVITY = ["open", "purchase", "login", "Open", "share"]
CLOSING = ["close", "delete_account", "ban"]
OTHER = ["email", "open_email", "closed_popup", ""]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    shape = rng.random()
    if shape < 0.02:
        return _bare(rng)
    large = shape > 0.96
    activity = rng.sample(ACTIVITY, rng.choice([1, 2, 2, 3]))
    closing = rng.sample(CLOSING, rng.choice([1, 2, 2, 3]))
    days = _days(rng)

    sunday = _sunday(rng)
    later = sunday + rng.choice([1, 2, 2, 3, 3, 4]) * 7 * DAY
    first_size = rng.randint(40, 90) if large else rng.choice([3, 5, 6, 6, 7, 7, 8])
    weeks = [sunday] * first_size + [later] * rng.randint(1, 3)
    people = []
    region = rng.choice([(-720, 840), (0, 840), (-720, 0)])
    for week in weeks:
        offset = _offset(rng, *region)
        people.append((offset, _in_week(rng, week) - timedelta(minutes=offset)))

    # The end for all is on or next to the end of a day of someone in the later week.
    anchor = rng.choice(people[first_size:])[1]
    until = anchor + (rng.choice(days) + 1) * DAY + rng.choice([0, 0, 0, -1, 1, -40000, 40000]) * SECOND
    until = max(until, sunday + 8 * DAY)

    users, events = [], []

    def add(user, kinds, at):
        events.append({"user": user, "type": rng.choice(kinds), "at": _write(rng, at)})

    names = rng.sample(range(1, 1000), len(people) + 3)
    for (offset, start), number in zip(people, names):
        user = f"u{number}"
        users.append({"id": user, "utc_offset": _text(offset)})
        add(user, activity, start)
        if rng.random() < 0.12:
            add(user, activity, start)
        for n in days:
            if rng.random() < 0.5:
                begins = start + n * DAY
                at = begins + rng.choice([0 if n else 1, 0 if n else 1, 86399, 86399, rng.randint(1, 86398)]) * SECOND
                add(user, activity, at)
                if rng.random() < 0.15:
                    events.append(dict(events[-1]))
            elif rng.random() < 0.3:
                add(user, activity, start + (n + 1) * DAY)
        end = _closing(rng, start, days)
        if end is not None:
            add(user, closing, end)
            if rng.random() < 0.5:
                add(user, activity, end + rng.choice([0, 0, 1, 3600]) * SECOND)
            if rng.random() < 0.4:
                add(user, closing, end + rng.randint(0, 9 * 86400) * SECOND)
        if rng.random() < 0.25:
            add(user, OTHER, start - rng.randint(1, 8 * 86400) * SECOND)
        if rng.random() < 0.25:
            add(user, OTHER, start + rng.choice(days) * DAY + rng.randint(1, 86399) * SECOND)

    # Users who are in no cohort: nothing at all, closed no later than the first activity, or active too late.
    for role, number in zip(rng.sample(["none", "closed", "late", "other"], rng.randint(1, 3)), names[len(people):]):
        user = f"u{number}"
        users.append({"id": user, "utc_offset": _text(_offset(rng, *region))})
        at = sunday + rng.randint(-9 * 86400, 0) * SECOND
        if role == "closed":
            add(user, closing, at)
            add(user, activity, at + rng.choice([0, 0, 1, 90000]) * SECOND)
        elif role == "late":
            add(user, activity, until + rng.choice([0, 0, 1, 8 * 86400]) * SECOND)
        elif role == "other":
            add(user, OTHER, at)

    rng.shuffle(users)
    rng.shuffle(events)
    return {"observed_until": _write(rng, until), "activity_types": activity, "closing_types": closing,
            "days": days, "users": users, "events": events}


def _bare(rng):
    """Next to nothing: no users, no events or no types."""
    until = _sunday(rng) + rng.randint(0, 7 * 86400) * SECOND
    users = [{"id": f"u{n}", "utc_offset": _text(_offset(rng))} for n in range(rng.randint(0, 2))]
    events = [{"user": user["id"], "type": "open", "at": _write(rng, until - 3 * DAY)} for user in users]
    return {"observed_until": _write(rng, until), "activity_types": rng.choice([[], ["open"]]), "closing_types": [],
            "days": _days(rng), "users": users, "events": events if rng.random() < 0.5 else []}


def _days(rng):
    pool = rng.choice([range(0, 4), range(0, 9), range(0, 9), range(0, 32), range(0, 32), range(0, 101)])
    days = set(rng.sample(pool, rng.randint(1, 4)))
    if rng.random() < 0.6:
        days.add(0)
    if rng.random() < 0.6:
        days.add(min(min(days) + 1, 100))
    return sorted(days)


def _sunday(rng):
    """Midnight of a Sunday, often one near a new year or the end of February."""
    if rng.random() < 0.3:
        day = datetime(rng.choice([2002, 2015, 2020, 2024, 2025, 2027, 2096]), *rng.choice([(1, 1), (2, 28), (12, 28)]))
    else:
        day = datetime(2023, 1, 1) + rng.randint(0, 1400) * DAY
    return day - day.isoweekday() % 7 * DAY


def _in_week(rng, sunday):
    """A local time in the week, half of the time within hours of one of its edges."""
    week = 7 * 86400
    seconds = rng.choice([0, 0, week - 1, week - 1, rng.randint(0, 43200), week - rng.randint(1, 43200),
                          rng.randint(86400, week - 86400), rng.randint(0, week - 1), rng.randint(0, week - 1)])
    return sunday + seconds * SECOND


def _closing(rng, start, days):
    if rng.random() < 0.55:
        return None
    ends = start + (rng.choice(days) + 1) * DAY
    return rng.choice([ends, ends, ends - SECOND, ends - SECOND, ends - rng.randint(2, 86000) * SECOND,
                       start + rng.randint(1, 86399) * SECOND])


def _offset(rng, low=-720, high=840):
    """Minutes from UTC, from `low` to `high`."""
    known = [-720, 840, -30, -210, -570, 345, 765, 0, *(rng.randint(-24, 28) * 30 for _ in range(3))]
    return rng.choice([minutes for minutes in known if low <= minutes <= high])


def _text(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _write(rng, at):
    offset = _offset(rng)
    return (at + timedelta(minutes=offset)).isoformat() + _text(offset)
