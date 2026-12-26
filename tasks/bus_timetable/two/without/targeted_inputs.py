"""Allowed inputs for the bus timetable, most of them near midnight and near the ends of the board."""
from datetime import date, timedelta

NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY = 1440
LATEST = 1799  # 29:59
IDS = ["a", "b", "c", "aa", "ab", "ba", "bb", "ca", "z", "zz", "abc", "b" * 8, "q", "m"]
LINES = [1, 2, 3, 9, 10, 11, 20, 90, 100, 999]


def generate(rng):
    """One input. `rng` is a random.Random."""
    today = _today(rng)
    clock = _now(rng)
    within = rng.choice([rng.randint(20, 180), rng.randint(120, 400), rng.randint(300, 900), rng.randint(900, 1440), 1440])
    if rng.random() < 0.03:
        within = rng.randint(1, 5)
    near = [today + timedelta(n) for n in (-1, 0, 1)]
    far = [today + timedelta(n) for n in (-8, -7, -6, -3, -2, 2, 3, 6, 7, 8)]

    holidays = {day for day in near if rng.random() < 0.4} | {day for day in far if rng.random() < 0.1}
    calendars = [_calendar(rng, name, today) for name in rng.sample(["work", "rest", "x", "night", "xa"], rng.randint(3, 5))]
    exceptions = {}
    for calendar in calendars:
        for day in near:
            if rng.random() < 0.35:
                exceptions[calendar["id"], day] = rng.random() < 0.6
        if rng.random() < 0.3:
            exceptions[calendar["id"], rng.choice(far)] = rng.random() < 0.5

    # Room at one end of the service times, so that a whole timetable can be moved over midnight.
    low, high = 0, LATEST
    if rng.random() < 0.5:
        if clock < 360:
            low = min(clock + rng.randint(1, 60), 400)
        elif clock >= 1080:
            high = LATEST - (DAY - clock) - rng.randint(0, 60)

    trips, updates, used = [], {}, []
    lines = rng.sample(LINES, rng.randint(3, 5))
    for name in rng.sample(IDS, rng.randint(6, 11)):
        trip = _trip(rng, name, lines, calendars, near, holidays, exceptions, updates, used, clock, within, low, high)
        for day in near:
            if (name, day) not in updates and rng.random() < 0.3:
                updates[name, day] = _delay(rng)
        if rng.random() < 0.2:
            updates[name, rng.choice(far)] = _delay(rng)
        trips.append(trip)
    updates = {key: delay for key, delay in updates.items() if delay != "none"}
    if rng.random() < 0.6:
        within = _until_a_departure(rng, trips, calendars, near, holidays, exceptions, updates, clock, within)

    if rng.random() < 0.03:
        trips, updates = [], {}
    data = {
        "calendars": calendars,
        "exceptions": [{"calendar": name, "day": str(day), "runs": runs} for (name, day), runs in exceptions.items()],
        "holidays": [str(day) for day in sorted(holidays)],
        "trips": trips,
        "updates": [{"trip": name, "day": str(day), "delay": delay} for (name, day), delay in updates.items()],
        "now": f"{today} {_text(clock)}",
        "within": within,
        "per_line": rng.choice([1, 2, 2, 3, 3, 4, 6, 20]),
    }
    for name in ("calendars", "exceptions", "holidays", "trips", "updates"):
        rng.shuffle(data[name])
    return data


def _until_a_departure(rng, trips, calendars, near, holidays, exceptions, updates, clock, within):
    """A time for the board to look ahead that ends just when some bus leaves, not far from `within` if possible."""
    running = {(c["id"], day) for c in calendars for day in near if _runs(c, day, holidays, exceptions)}
    ends = []
    for trip in trips:
        first, last = (int(trip[name][:2]) * 60 + int(trip[name][3:]) for name in ("first", "last"))
        for i, day in enumerate(near):
            if (trip["calendar"], day) in running:
                start = (i - 1) * DAY + max(0, updates.get((trip["id"], day)) or 0) - clock
                ends += [time for time in range(start + first, start + last + 1, trip["every"]) if 1 <= time <= DAY]
    ends = sorted(ends, key=lambda time: abs(time - within))[:6]
    return rng.choice(ends) if ends else within


def _today(rng):
    year = rng.randint(2001, 2098)
    if rng.random() < 0.3:
        month, day = rng.choice([(1, 1), (12, 31), (2, 28), (3, 1)])
        found = date(year, month, day) + timedelta(rng.choice([-1, 0, 0, 1]))
        return min(max(found, date(2001, 1, 1)), date(2098, 12, 31))
    return date(year, 1, 1) + timedelta(rng.randrange(365))


def _now(rng):
    kind = rng.random()
    if kind < 0.05:
        return 0
    if kind < 0.6:
        return rng.randrange(0, 360)
    if kind < 0.85:
        return rng.randrange(1140, DAY)
    return rng.randrange(DAY)


def _text(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _delay(rng):
    kind = rng.random()
    if kind < 0.25:
        return None
    if kind < 0.45:
        return rng.choice([-60, -1, -rng.randint(2, 59)])
    if kind < 0.5:
        return 0
    if kind < 0.8:
        return rng.randint(1, 60)
    return rng.choice([600, rng.randint(61, 600), rng.randint(300, 600)])


def _calendar(rng, name, today):
    start, end = -rng.randint(10, 200), rng.randint(10, 200)
    if rng.random() < 0.45:
        start = rng.choice([-1, 0, 0, 1])
    if rng.random() < 0.45:
        end = rng.choice([-1, 0, 0, 1])
    if end < start:
        start = -rng.randint(10, 200)
    weekdays = [day for day in NAMES if rng.random() < 0.65]
    rng.shuffle(weekdays)
    return {"id": name, "weekdays": weekdays, "from": str(today + timedelta(start)), "to": str(today + timedelta(end))}


def _runs(calendar, day, holidays, exceptions):
    if (calendar["id"], day) in exceptions:
        return exceptions[calendar["id"], day]
    weekday = "sun" if day in holidays else NAMES[day.weekday()]
    return calendar["from"] <= str(day) <= calendar["to"] and weekday in calendar["weekdays"]


def _trip(rng, name, lines, calendars, near, holidays, exceptions, updates, used, clock, within, low, high):
    """A trip with one departure at a chosen moment. Moments are minutes since the start of today."""
    end = clock + within
    trip = {"id": name, "line": rng.choice(lines)}
    if low == 0 and high == LATEST and rng.random() < 0.25:  # longer than a day, so two service days meet
        every = rng.choice([240, 360, 480, 720, 1440])
        first = rng.randint(0, 359)
        if clock < 350:
            first = rng.randint(clock + 1, 359)
        elif clock + within > DAY:
            first = rng.randint(0, min(359, clock + within - DAY))
        both = [c for c in calendars for a, b in (near[:2], near[1:])
                if _runs(c, a, holidays, exceptions) and _runs(c, b, holidays, exceptions)]
        return trip | {"calendar": rng.choice(both or calendars)["id"], "first": _text(first),
                       "last": _text(rng.randint(first + DAY, LATEST)), "every": every}
    for attempt in range(30):
        calendar, i = rng.choice(calendars), rng.randrange(3)
        if attempt < 15 and not _runs(calendar, near[i], holidays, exceptions) and rng.random() < 0.8:
            continue
        delay = "none" if rng.random() < 0.3 else _delay(rng)
        late = delay if type(delay) is int and delay > 0 else 0
        if used and rng.random() < 0.35:
            planned = rng.choice(used)
        else:
            planned = rng.choice([clock, clock + 1, end, end + 1, *(rng.randint(clock + 1, end) for _ in range(4))]) - late
        time = planned - (i - 1) * DAY
        if low <= time <= high:
            break
    else:
        time, delay, planned = rng.randint(low, high), "none", None
    if planned is not None:
        used.append(planned)
        updates[name, near[i]] = delay
    every = rng.choice([5, 7, 10, 15, 20, 30, 45, 60, 90, 120, rng.randint(5, 200), 1440])
    first = time - every * min(rng.choice([0, 0, 1, 2, 4]), (time - low) // every)
    final = time + every * min(rng.choice([0, 0, 1, 2, 4]), (high - time) // every)
    last = min(final + rng.choice([0, 0, every - 1, rng.randrange(every)]), high)
    return trip | {"calendar": calendar["id"], "first": _text(first), "last": _text(last), "every": every}
