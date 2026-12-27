"""Inputs aimed at the rules of spec.md. Every choice is made through `rng`."""
from datetime import date, timedelta

DAY = timedelta(days=1)


def generate(rng):
    begin = _begin(rng)
    length = rng.choice([62, 62, 62, 61, rng.randint(1, 10), rng.randint(20, 45), rng.randint(20, 62)])
    end = begin + (length - 1) * DAY
    period = [begin + i * DAY for i in range(length)]
    hot = rng.sample(range(1, 8), rng.randint(2, 4))
    if rng.random() < 0.5:
        hot[0] = rng.choice([begin, end]).isoweekday()
        hot = list(dict.fromkeys(hot))
    only_weekly = rng.random() < 0.35
    rooms, clocks = [], []
    for name in rng.sample(["oak", "elm", "ash", "z", "attic", "a", "cellar"], rng.choice([1, 1, 2, 2, 3])):
        rooms.append({"name": name, "gap": rng.choice([0, 0, 1, 15, 30, 120, rng.randint(2, 119)])})
        clocks.append(clocks[0] if clocks and rng.random() < 0.5 else _clock(rng, rooms[-1]["gap"]))
    names = _names(rng)
    levels = rng.sample(range(1, 10), rng.randint(1, 3))
    size = rng.randint(10, 14) if rng.random() < 0.06 else rng.randint(3, 8)
    closed_some = rng.random() < 0.5
    series, seen = [], []
    for _ in range(size):
        room = rng.randrange(len(rooms))
        one, dates = _series(rng, begin, end, hot, only_weekly)
        start, minutes = _booking(rng, clocks[room])
        one = {"id": names.pop(), "room": rooms[room]["name"], "priority": rng.choice(levels), **one,
               "start": start, "minutes": minutes, "skip": [], "moves": []}
        series.append(one)
        seen.append(dates)
    inside = [day for dates in seen for day in dates if begin <= day <= end]
    closed = set()
    if closed_some:
        for _ in range(rng.randint(1, 4)):
            closed.add(rng.choice(inside) if inside and rng.random() < 0.7 else rng.choice([*period, begin - DAY, end + DAY]))
    for one, dates in zip(series, seen):
        _exceptions(rng, one, dates, period, sorted(closed), inside, clocks[[r["name"] for r in rooms].index(one["room"])])
    closed = [day.isoformat() for day in closed]
    closed.sort()
    rng.shuffle(closed)
    return {"from": begin.isoformat(), "to": end.isoformat(), "closed": closed, "rooms": rooms, "series": series}


def _begin(rng):
    year = rng.randint(2022, 2030)
    kind = rng.random()
    if kind < 0.35:  # around the turn of the year
        return date(year, 12, 1) + rng.randint(0, 45) * DAY
    if kind < 0.65:  # a period of 62 days can hold two 31sts with a shorter month between them
        return date(year, rng.choice([1, 3, 5, 8, 10]), rng.choice([29, 30, 31, 31]))
    return date(year, 1, 1) + rng.randint(0, 364) * DAY


def _names(rng):
    names = ["a", "b", "zz", "chess", "yoga", "standup", "board", "review", "music", "drama", "choir", "ab", "m",
             "physics", "art", "tea", "wwwwwwwwwwww"]
    rng.shuffle(names)
    return names


def _clock(rng, gap):
    """Starts of one room, spaced so that bookings follow each other with about `gap` minutes between."""
    minutes = rng.choice([30, 45, 60, 90, rng.randint(1, 200)])
    origin = rng.choice([0, 540, 600, 1439 - minutes, 1440 - minutes - gap, 1380, rng.randint(0, 1200)])
    return max(origin, 0), minutes, gap


def _booking(rng, clock):
    origin, minutes, gap = clock
    start = origin + rng.choice([0, 0, 1, 1, 2]) * (minutes + gap) + rng.choice([0, 0, 0, -1, 1])
    length = rng.choice([minutes] * 5 + [2 * minutes + gap, 3 * (minutes + gap), 1440, 1440 - gap, rng.randint(1, 300)])
    if length > minutes and rng.random() < 0.6:
        start = origin - rng.choice([0, 1, minutes // 2])
    return _time(start % 1440), min(max(length, 1), 1440)


def _time(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def _series(rng, begin, end, hot, only_weekly):
    """The fields that say on which days a series is held, and days to choose skips and moves from."""
    length = (end - begin).days
    where = rng.random()
    if where < 0.45:
        first = begin + rng.randint(0, min(length, 14)) * DAY
    elif where < 0.95:
        first = begin - rng.choice([rng.randint(1, 14), rng.randint(10, 70), rng.randint(60, 330)]) * DAY
    else:
        first = begin + rng.randint(0, length + 10) * DAY
    dates = []
    if only_weekly or rng.random() < 0.65:
        repeat, every = "weekly", rng.choice([1, 1, 2, 2, 2, 3, 3, 4, 5])
        weekdays = rng.sample(hot, rng.randint(1, len(hot)))
        if rng.random() < 0.15:
            weekdays = rng.sample(range(1, 8), rng.randint(5, 7))
        week = first - first.weekday() * DAY
        while week <= end + 40 * DAY:
            dates += [week + (n - 1) * DAY for n in sorted(weekdays) if week + (n - 1) * DAY >= first]
            week += 7 * every * DAY
    else:
        repeat, every, weekdays = "monthly", rng.choice([1, 1, 1, 1, 2, 2, 3, 5]), []
        wanted = rng.choice([31, 31, 30, 29, 28, first.day, begin.day, end.day])
        while first.day != wanted:
            first -= DAY
        for ahead in range(0, 30, every):
            month = first.month - 1 + ahead
            try:
                day = date(first.year + month // 12, month % 12 + 1, first.day)
            except ValueError:
                continue
            if day <= end + 40 * DAY:
                dates.append(day)
    inside = [i for i, day in enumerate(dates) if begin <= day <= end]
    times = stop = None
    ending = rng.random()
    if ending < 0.4:
        times = min(200, max(1, (rng.choice(inside) if inside else len(dates)) + rng.randint(0, 2)))
    if 0.3 < ending < 0.6:
        stop = dates[rng.choice(inside)] if inside else begin + rng.randint(0, length) * DAY
        stop += rng.choice([0, 0, 1]) * DAY
    kept = [day for day in dates[:times] if stop is None or day < stop]
    fields = {"first": first.isoformat(), "repeat": repeat, "every": every, "weekdays": weekdays, "times": times,
              "stop": stop and stop.isoformat()}
    return fields, kept or dates[:3]


def _exceptions(rng, one, dates, period, closed, inside, clock):
    near = [day for day in dates if period[0] - 40 * DAY <= day <= period[-1] + 40 * DAY]
    if not near:
        return
    held = [day for day in near if period[0] <= day <= period[-1]] or near
    skip, moves = set(), {}
    if rng.random() < 0.4:
        skip = {rng.choice(near[:6] if rng.random() < 0.5 else held) for _ in range(rng.randint(1, 3))}
    if rng.random() < 0.5:
        for _ in range(rng.randint(1, 3)):
            old = rng.choice(held if rng.random() < 0.6 else near)
            kind = rng.random()
            start = _booking(rng, clock)[0] if rng.random() < 0.6 else one["start"]
            if kind < 0.15:
                new, start = old, one["start"]
            elif kind < 0.3:
                new = rng.choice([*held, *sorted(skip), *sorted(moves)])
            elif kind < 0.65 and inside:
                new = rng.choice(inside)
            elif kind < 0.75:
                new = rng.choice([period[0] - DAY, period[-1] + DAY, *closed])
            elif kind < 0.85:
                new = rng.choice([period[0], period[-1]])
            else:
                new = rng.choice(period)
            moves[old] = (new, start)
        if rng.random() < 0.15:
            skip.add(rng.choice(sorted(moves)))
    one["skip"] = [day.isoformat() for day in sorted(skip)]
    rng.shuffle(one["skip"])
    one["moves"] = [{"date": old.isoformat(), "to_date": new.isoformat(), "to_start": start}
                    for old, (new, start) in moves.items()]
