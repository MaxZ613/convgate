"""Inputs around midnight, the ends of the board, special days, ties and full lines."""
from datetime import date, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY = 1440
LATEST = 1799
IDS = ["a", "aa", "ab", "abc", "b", "ba", "bus", "c", "ca", "d", "late", "m", "night", "owl", "x", "z", "za", "zz"]
LINES = [[9, 10], [2, 10, 100], [1, 2, 3], [7], [30, 4, 200], [99, 100]]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.04
    today = _today(rng)
    now = _now(rng)
    within = _within(rng, now)
    days = [today + timedelta(offset) for offset in (-2, -1, 0, 1, 2)]

    names = _letters(rng, rng.randint(10, 20) if large else rng.choice([1, 2, 2, 3, 3]))
    calendars = [_calendar(rng, name, today) for name in names]
    exceptions = [{"calendar": name, "day": str(day), "runs": rng.random() < 0.6}
                  for name in names for day in days if rng.random() < 0.28]
    holidays = [str(day) for day in days if rng.random() < 0.25]
    if rng.random() < 0.3:
        holidays.append(str(today + timedelta(rng.randint(3, 60))))

    lines = rng.choice(LINES)
    ids = _letters(rng, rng.randint(15, 50)) if large else rng.sample(IDS, rng.randint(3, 7))
    trips, updates = [], {}
    for name in ids:
        offset = _offset(rng, now, within)
        delay = _delay(rng)
        if trips and rng.random() < 0.25:
            other = rng.choice(trips)
            times = {key: other[key] for key in ("first", "last", "every")}
        elif rng.random() < 0.12:
            times = _all_day(rng, now, within)
        else:
            times = _times(rng, now, within, offset, max(0, delay or 0) if delay != "none" else 0)
        trips.append({"id": name, "line": rng.choice(lines), "calendar": rng.choice(names), **times})
        if delay != "none":
            updates[name, str(today + timedelta(offset))] = delay
        for day in days:
            if rng.random() < 0.12 and len(updates) < 100:
                extra = _delay(rng)
                if extra != "none":
                    updates.setdefault((name, str(day)), extra)

    data = {
        "calendars": calendars,
        "exceptions": exceptions,
        "holidays": holidays,
        "trips": trips,
        "updates": [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()][:100],
        "now": f"{today} {_clock(now)}",
        "within": within,
        "per_line": rng.choice([1, 1, 2, 2, 2, 3, 3, 4, 6, 20]),
    }
    for key in ("calendars", "exceptions", "holidays", "trips", "updates"):
        rng.shuffle(data[key])
    return data


def _today(rng):
    year = rng.randint(2001, 2098)
    kind = rng.random()
    if kind < 0.12:
        day = date(year, 1, 1)
    elif kind < 0.22:
        day = date(rng.randrange(2004, 2097, 4), 2, 29)
    elif kind < 0.28:
        day = date(year, 3, 1)
    elif kind < 0.42:
        month = rng.choice([3, 11])
        day = date(year, month, 8 if month == 3 else 1)
        day += timedelta(6 - day.weekday())
    else:
        return date(year, 1, 1) + timedelta(rng.randrange(365))
    day += timedelta(rng.choice([-1, 0, 0, 1]))
    return min(max(day, date(2001, 1, 1)), date(2098, 12, 31))


def _now(rng):
    kind = rng.random()
    if kind < 0.08:
        return rng.choice([0, 1, DAY - 1])
    if kind < 0.45:
        return rng.randrange(0, 360, 5)
    if kind < 0.8:
        return rng.randrange(1200, DAY, 5)
    return rng.randrange(DAY)


def _within(rng, now):
    kind = rng.random()
    if kind < 0.08:
        return DAY
    if kind < 0.16:
        return DAY - now
    if kind < 0.3:
        return rng.randrange(240, DAY, 10)
    if kind < 0.35:
        return rng.randint(1, 20)
    return rng.randrange(30, 240, 5)


def _offset(rng, now, within):
    offsets = [-1, -1, 0, 0, 0] if now < 900 else [-1, 0, 0, 0]
    if now + within >= DAY:
        offsets += [1, 1]
    return rng.choice(offsets)


def _delay(rng):
    kind = rng.random()
    if kind < 0.3:
        return "none"
    if kind < 0.5:
        return None
    if kind < 0.65:
        return -rng.randint(1, 60)
    if kind < 0.7:
        return 0
    if kind < 0.93:
        return rng.randrange(5, 90, 5)
    return rng.randint(90, 600)


def _calendar(rng, name, today):
    start = today + timedelta(rng.choice([-1, 0, 1]) if rng.random() < 0.35 else -rng.randint(2, 200))
    end = today + timedelta(rng.choice([-1, 0, 1]) if rng.random() < 0.35 else rng.randint(2, 200))
    weekdays = [day for day in WEEKDAYS if rng.random() < 0.65]
    rng.shuffle(weekdays)
    return {"id": name, "weekdays": weekdays, "from": str(min(start, end)), "to": str(max(start, end))}


def _times(rng, now, within, offset, late):
    """A trip with a departure expected at a chosen moment, if its service day allows that."""
    end = now + within
    moment = rng.choice([now, now + 1, now + 5, end, end, end + 1, DAY, rng.randint(now, end), rng.randint(now, end)])
    service = min(max(moment - late - offset * DAY, 0), LATEST)
    every = rng.choice([10, 15, 20, 20, 30, 30, 45, 60, 7, 1440])
    if within > 300:
        every = max(every, 30)
    before = rng.choice([0, 0, 1, 2, 3, 8])
    after = rng.choice([0, 0, 1, 2, 3, 8])
    first = service - min(before, service // every) * every
    last = service + min(after, (LATEST - service) // every) * every
    if rng.random() < 0.5:
        last = min(LATEST, last + rng.randrange(1, every))
    return {"first": _clock(first), "last": _clock(last), "every": every}


def _all_day(rng, now, within):
    """A trip whose service days overlap at the same minutes."""
    every = rng.choice([60, 90, 120] if within > 300 else [20, 30, 60])
    first = rng.randrange(0, 60, 5)
    return {"first": _clock(first), "last": _clock(rng.randrange(1600, LATEST + 1)), "every": every}


def _letters(rng, count):
    names = set()
    while len(names) < count:
        names.add("".join(rng.choice("abcdxyz") for _ in range(rng.randint(1, 4))))
    names = sorted(names)
    rng.shuffle(names)
    return names


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"
