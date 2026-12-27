"""Inputs aimed at the rules of spec.md: the ends of the board, midnight, service days, calendars, ties and per_line."""
from datetime import date, timedelta

DAY = 1440
LATEST = 1799  # 29:59
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    today = _today(rng)
    now = today.toordinal() * DAY + _minute(rng)
    within = rng.choice([rng.randint(1, 30), rng.randint(20, 90), rng.randint(60, 240), rng.randint(200, 1439), 1440])
    days = [today + timedelta(shift) for shift in (-1, 0, 1)]
    holidays = {str(day) for day in days if rng.random() < 0.4}
    if rng.random() < 0.3:
        holidays.add(str(today + timedelta(rng.choice([-7, -2, 2, 7]))))

    names = rng.sample(["a", "b", "ab", "work", "rest", "z", "night"], rng.randint(3, 4))
    calendars = [_calendar(rng, name, days, holidays) for name in names]
    exceptions = {}
    for name in names:
        for day in days:
            if rng.random() < 0.17:
                exceptions[name, str(day)] = rng.random() < 0.6
        if rng.random() < 0.1:
            exceptions[name, str(today + timedelta(rng.choice([-7, -2, 2, 7])))] = rng.random() < 0.5

    lines = rng.sample(rng.choice([[2, 10, 9], [9, 10, 100], [3, 21, 200], [7, 8, 11]]), rng.randint(1, 3))
    # Moments that several departures share: both ends of the board, its inside and the midnights.
    moments = [now, now + 1, now + 1, now + within, now + within, now + within + 1]
    moments += [rng.randint(now + 1, now + within) for _ in range(3)]
    moments += [m for m in (today.toordinal() * DAY, (today.toordinal() + 1) * DAY) if now < m <= now + within]

    count = rng.randint(20, 50) if rng.random() < 0.05 else rng.randint(5, 11)
    ids = rng.sample(["a", "b", "c", "z", "aa", "ab", "ba", "zz", "abc", "bus", "owl", "late"], min(count, 12))
    ids += [f"x{chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(count - len(ids))]
    trips, updates = [], {}
    for name in ids:
        trip, day, delay = _trip(rng, name, moments, within)
        trip["line"], trip["calendar"] = rng.choice(lines), rng.choice(names)
        trips.append(trip)
        if delay != "none":
            updates[name, day] = delay
        if rng.random() < 0.25:
            other = str(date.fromisoformat(day) + timedelta(rng.choice([-1, 1])))
            updates[name, other] = rng.choice([None, rng.randint(1, 90), rng.randint(-60, 0)])

    exceptions = [{"calendar": name, "day": day, "runs": runs} for (name, day), runs in exceptions.items()]
    updates = [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()]
    holidays = sorted(holidays)
    for items in (exceptions, updates, holidays, trips):
        rng.shuffle(items)
    return {
        "calendars": calendars,
        "exceptions": exceptions,
        "holidays": holidays,
        "trips": trips,
        "updates": updates[:100],
        "now": f"{date.fromordinal(now // DAY)} {_clock(now % DAY)}",
        "within": within,
        "per_line": rng.choice([1, 2, 2, 3, 3, 4, 6, 20]),
    }


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _today(rng):
    year, kind = rng.randint(2001, 2098), rng.random()
    if kind < 0.2:  # the days on which clocks change in many places
        year = rng.randint(2007, 2037)
        month, sunday = rng.choice([(3, 8), (11, 1), (3, 25), (10, 25)])
        start = date(year, month, sunday)
        return start + timedelta((6 - start.weekday()) % 7 + rng.choice([-1, 0, 0, 1]))
    if kind < 0.45:  # around the end of a month, a year or February
        month = rng.choice([1, 1, 3, 3, rng.randint(1, 12)])
        year = max(year, 2002) if rng.random() < 0.5 else rng.randrange(2004, 2097, 4)
        return date(year, month, 1) + timedelta(rng.choice([-2, -1, 0, 1]))
    return date(year, 1, 1) + timedelta(rng.randrange(365))


def _minute(rng):
    kind = rng.random()
    if kind < 0.25:
        return rng.randint(DAY - 90, DAY - 1)
    if kind < 0.5:
        return rng.randint(0, 90)
    if kind < 0.65:
        return rng.randint(0, 420)
    return rng.randrange(DAY)


def _calendar(rng, name, days, holidays):
    start = rng.choice([days[0], days[1], days[1], days[2]] + [days[0] - timedelta(rng.randint(0, 200))] * 5)
    end = rng.choice([days[0], days[1], days[1], days[2]] + [days[2] + timedelta(rng.randint(0, 200))] * 5)
    names = {WEEKDAYS[day.weekday()] for day in days}
    kind = rng.random()
    if kind < 0.2:
        weekdays = ["sun"]
    elif kind < 0.4:
        weekdays = WEEKDAYS[:6]
    elif kind < 0.5:
        weekdays = list(WEEKDAYS)
    elif kind < 0.65:
        weekdays = [rng.choice(sorted(names))]
    else:
        weekdays = [day for day in WEEKDAYS if rng.random() < 0.65]
    weekdays = list(weekdays)
    if rng.random() < 0.5:
        rng.shuffle(weekdays)
    return {"id": name, "weekdays": weekdays, "from": str(min(start, end)), "to": str(max(start, end))}


def _trip(rng, name, moments, within):
    """A trip with a departure expected, or planned, at one of the moments; the service day of it; and its update."""
    kind = rng.random()
    if kind < 0.45:
        delay = "none"
    elif kind < 0.62:
        delay = None
    elif kind < 0.86:
        delay = rng.choice([rng.randint(1, 15), rng.randint(5, 90), rng.randint(60, 600)])
    else:
        delay = rng.randint(-60, 0)
    planned = rng.choice(moments)
    if type(delay) is int and (delay > 0 or rng.random() < 0.5) and rng.random() < 0.8:
        planned -= delay
    day, service = divmod(planned, DAY)
    if service + DAY <= LATEST and rng.random() < 0.6:
        day, service = day - 1, service + DAY
    if (service < 360 or service >= DAY) and rng.random() < 0.3:  # the same moment on two service days
        first = service % DAY
        every = rng.choice([DAY, DAY, 720, 480, 360])
        last = min(LATEST, first + DAY + rng.choice([0, 0, rng.randint(0, 60)]))
    else:
        every = rng.choice([rng.randint(5, 15), rng.randint(10, 60), rng.randint(20, 90), rng.randint(60, DAY),
                            min(DAY, max(5, within))])
        first = service - every * min(service // every, rng.choice([0, 0, 1, 2, 5]))
        last = service + every * min((LATEST - service) // every, rng.choice([0, 0, 1, 3, 8]))
        last = min(LATEST, last + rng.choice([0, 0, every - 1, rng.randrange(every)]))
    trip = {"id": name, "line": 0, "calendar": "", "first": _clock(first), "last": _clock(last), "every": every}
    return trip, str(date.fromordinal(day)), delay
