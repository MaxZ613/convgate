"""Inputs for bus_timetable, made to sit on the edges of the rules of spec.md."""
from datetime import date, timedelta

NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
IDS = ["b", "aa", "ab", "z", "ba", "c", "cab", "ca", "zz", "a", "az", "m", "mm", "bz"]


def clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def generate(rng):
    if rng.random() < 0.2:
        today = date(rng.randint(2001, 2097), *rng.choice([(1, 1), (12, 31), (3, 1), (2, 28)]))
    else:
        today = date(2001, 1, 2) + timedelta(rng.randrange(35000))
    late = rng.random() < 0.45  # a now in the evening, with room to shift all service times past midnight
    if late:
        now = rng.randint(1290, 1439)
    else:
        now = rng.choice([rng.randint(0, 330), rng.randint(0, 330), rng.randint(360, 1439), 0, 1439])
    within = rng.choice([rng.randint(20, 90), rng.randint(60, 240), rng.randint(60, 240), rng.randint(1, 1440), 1440])
    days = [today + timedelta(n) for n in (-1, 0, 1)]

    holidays = {str(day) for day in days if rng.random() < 0.3}
    holidays |= {str(today + timedelta(rng.randint(-20, 20))) for _ in range(rng.randint(0, 3))}

    calendars, exceptions = [], []
    for name in rng.sample(["w", "ex", "sat", "daily", "q", "xx", "s"], rng.randint(4, 6)):
        near = [day.weekday() for day in days]
        weekdays = {NAMES[n] for n in near if rng.random() < 0.65}
        weekdays |= {n for n in NAMES if rng.random() < 0.25}
        if rng.random() < 0.3:
            weekdays ^= {"sun"}
        start = today + timedelta(rng.choice([-1, -1, 0, 0, 1, -40, -40, -300]))
        end = today + timedelta(rng.choice([-1, 0, 0, 1, 1, 30, 30, 300]))
        start, end = min(start, end), max(start, end)
        weekdays = sorted(weekdays)
        rng.shuffle(weekdays)
        calendars.append({"id": name, "weekdays": weekdays, "from": str(start), "to": str(end)})
        chance = rng.choice([0, 0.3, 0.3, 1])
        exceptions += [{"calendar": name, "day": str(day), "runs": rng.random() < 0.6}
                       for day in days if rng.random() < chance]
        if rng.random() < 0.3:
            exceptions.append({"calendar": name, "day": str(today + timedelta(rng.choice([-7, 7, -2, 2]))),
                               "runs": rng.random() < 0.5})

    lines = rng.sample([1, 2, 9, 10, 11, 100, 999], rng.randint(2, 3))
    trips, updates = [], []
    for name in rng.sample(IDS, rng.randint(8, 12)):
        every = rng.choice([5, 7, 10, 10, 15, 20, 20, 30, 45, 60, 1440])
        offsets = [n for n in ((0, 0, 1) if late else (-1, 0, 0, 1)) if 0 <= now - n * 1440 + within and now - n * 1440 < 1790]
        offset = rng.choice(offsets)
        delay = rng.choice([0, 0, 0, None, None, -5, -60, 3, 10, 20, 60, 600, rng.randint(1, 120)])
        wait = max(0, delay or 0)
        # one departure is due on or next to an edge of the board, or anywhere on it
        due = rng.choice([now, now + 1, now + within, now + within + 1, now + rng.randint(1, within),
                          now + rng.randint(1, within), now + 10 * rng.randint(1, 4)])
        anchor = min(max(due - wait - offset * 1440, 0), 1799)
        first = max(anchor % every if anchor < every * 9 else 0, anchor - every * rng.choice([0, 1, 1, 2, 5, 9]))
        most = 1620 if late and anchor <= 1620 else 1799
        final = first + every * rng.randint(0, (most - first) // every) if rng.random() < 0.3 else (
            anchor - (anchor - first) % every + every * rng.choice([0, 0, 1, 2, 3]))
        while final > most:
            final -= every
        final = max(final, first)
        last = final if rng.random() < 0.6 else min(most if most > final else final, final + rng.randint(1, every - 1))
        trips.append({"id": name, "line": rng.choice(lines), "calendar": rng.choice(calendars)["id"],
                      "first": clock(first), "last": clock(last), "every": every})
        for n, day in zip((-1, 0, 1), days):
            if n == offset:
                if delay != 0 or rng.random() < 0.3:
                    updates.append({"trip": name, "day": str(day), "delay": delay})
            elif rng.random() < 0.35:
                updates.append({"trip": name, "day": str(day), "delay": rng.choice([None, -20, 0, 7, 45, 300, 600])})
    for rows in (calendars, exceptions, trips, updates):
        rng.shuffle(rows)
    holidays = sorted(holidays)
    rng.shuffle(holidays)
    return {"calendars": calendars, "exceptions": exceptions, "holidays": holidays, "trips": trips, "updates": updates,
            "now": f"{today} {clock(now)}", "within": within, "per_line": rng.choice([1, 2, 2, 3, 3, 4, 6, 20])}
