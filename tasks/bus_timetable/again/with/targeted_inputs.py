"""Inputs for bus_timetable: trips placed around the board, its ends, midnight and special days."""
from datetime import date, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY = 1440
LAST_MINUTE = 1799
SPECIAL_DAYS = [(2, 28), (2, 29), (3, 1), (12, 31), (1, 1), (3, 10), (3, 31), (10, 27), (11, 3)]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.03
    today = _today(rng)
    now = _now(rng)
    within = _within(rng)
    holidays = {_day(today, offset) for offset in (-1, 0, 1) if rng.random() < 0.25}
    holidays |= {_day(today, rng.choice([-7, -3, -2, 2, 3, 7])) for _ in range(rng.randint(0, 2))}

    calendars, exceptions = [], {}
    for name in _names(rng, 20 if large else rng.randint(3, 5)):
        calendars.append(_calendar(rng, name, today))
        for offset in (-1, 0, 1):
            if rng.random() < 0.25:
                exceptions[name, _day(today, offset)] = rng.random() < 0.6
        if rng.random() < 0.3:
            exceptions[name, _day(today, rng.choice([-7, -2, 2, 7]))] = rng.random() < 0.5

    lines = rng.choice([[2, 10], [9, 10, 100], [3, 20, 21], [7], [1, 12, 5, 999]])
    trips, updates, moments = [], {}, []
    for name in _names(rng, 50 if large else rng.randint(6, 13)):
        trip, offset, delay = _trip(rng, name, now, within, moments)
        trip["line"] = rng.choice(lines)
        running = [c["id"] for c in calendars if _runs(c, today + timedelta(offset), holidays, exceptions)]
        others = [c["id"] for c in calendars]
        trip["calendar"] = rng.choice(running if running and rng.random() < 0.75 else others)
        trips.append(trip)
        if delay != 0 or rng.random() < 0.1:
            updates[name, _day(today, offset)] = delay
        if rng.random() < 0.3:
            other = _day(today, rng.choice([-7, -2, -1, 0, 1, 2]))
            updates.setdefault((name, other), rng.choice([None, rng.randint(-60, -1), rng.randint(1, 60)]))

    data = {
        "calendars": calendars,
        "exceptions": [{"calendar": name, "day": day, "runs": runs} for (name, day), runs in exceptions.items()],
        "holidays": sorted(holidays),
        "trips": trips,
        "updates": [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()],
        "now": f"{today} {_clock(now)}",
        "within": within,
        "per_line": rng.choice([1, 2, 2, 3, 3, 4, 5, 8, 20]),
    }
    for name in ("calendars", "exceptions", "holidays", "trips", "updates"):
        rng.shuffle(data[name])
    return data


def _today(rng):
    if rng.random() < 0.2:
        month, day = rng.choice(SPECIAL_DAYS)
        year = rng.randrange(2004, 2097, 4) if (month, day) == (2, 29) else rng.randint(2001, 2098)
        return date(year, month, day)
    return date(2001, 1, 1) + timedelta(rng.randrange(35_000))


def _now(rng):
    kind = rng.random()
    if kind < 0.35:
        return rng.choice([0, rng.randint(0, 60), rng.randint(0, 300)])
    if kind < 0.65:
        return rng.choice([1439, rng.randint(1380, 1439), rng.randint(1200, 1439)])
    return rng.randrange(DAY)


def _within(rng):
    kind = rng.random()
    if kind < 0.1:
        return rng.randint(1, 20)
    if kind < 0.85:
        return rng.randint(20, 240)
    return rng.choice([1440, rng.randint(240, 1440)])


def _names(rng, count):
    names = set()
    while len(names) < count:
        names.add("".join(rng.choice("abcz") for _ in range(rng.choice([1, 1, 2, 2, 3, 8]))))
    return rng.sample(sorted(names), count)


def _calendar(rng, name, today):
    kind = rng.random()
    if kind < 0.3:
        weekdays = WEEKDAYS[:rng.choice([5, 6])]
    elif kind < 0.5:
        weekdays = ["sun"] if rng.random() < 0.5 else ["sat", "sun"]
    elif kind < 0.65:
        weekdays = list(WEEKDAYS)
    else:
        weekdays = [day for day in WEEKDAYS if rng.random() < 0.55]
    start = rng.choice([-1, 0, 1, None, None, None])
    end = rng.choice([-1, 0, 1, None, None, None])
    start = -rng.randint(2, 200) if start is None else start
    end = rng.randint(2, 200) if end is None else max(start, end)
    return {"id": name, "weekdays": rng.sample(weekdays, len(weekdays)),
            "from": _day(today, start), "to": _day(today, end)}


def _runs(calendar, day, holidays, exceptions):
    text = str(day)
    if (calendar["id"], text) in exceptions:
        return exceptions[calendar["id"], text]
    weekday = "sun" if text in holidays else WEEKDAYS[day.weekday()]
    return calendar["from"] <= text <= calendar["to"] and weekday in calendar["weekdays"]


def _trip(rng, name, now, within, moments):
    """A trip, the service day (0 is today) on which one departure is placed near the board, and the delay on it."""
    if rng.random() < 0.08:
        first = rng.randint(0, 300)
        every = rng.choice([60, 90, 120, 180, 240, 360, 480, 720, 1440])
        return _times(name, first, rng.randint(first + DAY, LAST_MINUTE), every), rng.choice([-1, 0]), 0

    delay = rng.choice([0] * 7 + [None] * 4 + [rng.randint(-60, -1)] * 3 + [rng.randint(1, 45)] * 5
                       + [rng.randint(60, 600)])
    late = max(0, delay or 0)
    end = now + within
    planned = rng.choice([now, now + 1, end, end, end + 1] + [rng.randint(now + 1, end)] * 8) - late
    if moments and rng.random() < 0.35:
        planned = rng.choice(moments)
    moments.append(planned)
    offsets = [offset for offset in (-1, 0, 1) if 0 <= planned - offset * DAY <= LAST_MINUTE]
    offset = rng.choice(offsets) if offsets else 0
    service = min(max(planned - offset * DAY, 0), LAST_MINUTE)
    every = rng.choice([rng.randint(5, 30), rng.randint(20, 120), rng.randint(20, 120), rng.randint(120, 1440)])
    before = min(rng.choice([0, 0, 1, 2, 5]), service // every)
    after = min(rng.choice([0, 0, 0, 1, 2, 5]), (LAST_MINUTE - service) // every)
    last = service + after * every
    if rng.random() < 0.4:
        last = min(last + rng.randint(1, every - 1), LAST_MINUTE)
    return _times(name, service - before * every, last, every), offset, delay


def _times(name, first, last, every):
    return {"id": name, "line": 1, "calendar": "", "first": _clock(first), "last": _clock(last), "every": every}


def _day(today, offset):
    return str(today + timedelta(offset))


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"
