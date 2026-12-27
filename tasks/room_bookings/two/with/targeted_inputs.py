"""Inputs for room_bookings in which the rules of the spec meet: ends of series, moves, midnight, gaps and order."""
from datetime import date, timedelta

DAY = timedelta(days=1)
NAMES = ["oak", "elm", "ash", "fir", "yew", "bay"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    begin = _begin(rng)
    length = rng.choice([1, 2, 5, 62]) if rng.random() < 0.06 else rng.randint(9, 24)
    end = begin + (length - 1) * DAY
    rooms = [{"name": name, "gap": rng.choice([0, 1, 10, 15, 30, 45, 120])}
             for name in rng.sample(NAMES, rng.choice([1, 2, 2, 3]))]
    size = rng.choice([5, 6, 7, 8]) if rng.random() < 0.93 else rng.randint(9, 14)
    priorities = rng.choice([[4], [4], [4, 4, 7], [2, 5], [3, 3, 4, 8]])
    ids = rng.sample("abcdefghijklmnopqrstuvwxyz", size)
    closed = {begin + rng.randrange(length) * DAY for _ in range(rng.randint(0, 3))}
    if rng.random() < 0.3:
        closed.add(begin + rng.choice([-1, length]) * DAY)

    series, main, held = [], rooms[0], {}
    for name in ids:
        room = main if rng.random() < 0.75 else rng.choice(rooms)
        monthly = rng.random() < 0.3
        every = rng.choice([1, 1, 2, 2, 3]) if rng.random() < 0.95 else rng.randint(4, 12)
        one = {"id": name, "room": room["name"], "priority": rng.choice(priorities), "first": None,
               "repeat": "monthly" if monthly else "weekly", "every": every, "weekdays": [], "times": None, "stop": None}
        first = _first(rng, begin, length, every, monthly)
        if not monthly:
            one["weekdays"] = rng.sample(range(1, 8), rng.choice([1, 2, 3, 4, 5, 6, 7]))
        one["first"] = first.isoformat()
        start, minutes = _slot(rng, room, series)
        dates = _hits(one, first, end + 40 * DAY)
        inside = [i for i, day in enumerate(dates) if begin <= day <= end]
        ending = rng.random()
        if inside and ending < 0.65:
            cut = rng.choice(inside[len(inside) // 3:])
            if ending < 0.4:  # a day that would be a date, or one near it
                one["stop"] = dates[cut] + rng.choice([0, 0, 0, 1, -1]) * DAY
            if ending > 0.33:
                one["times"] = min(200, max(1, cut + rng.choice([0, 1])))
        real = [day for day in dates if one["stop"] is None or day < one["stop"]][:one["times"]]
        one["start"], one["minutes"] = _time(start), minutes

        nearby = [day for day in real if begin - 9 * DAY <= day <= end + 30 * DAY] or real[-3:]
        skip = set(rng.sample(nearby, min(len(nearby), rng.choice([0, 1, 1, 2]))))
        if rng.random() < 0.3:
            skip.add(begin + rng.randrange(length) * DAY)
        sources = set(rng.sample(nearby, min(len(nearby), rng.choice([0, 1, 2, 3, 3]))))
        if skip and rng.random() < 0.35:
            sources.add(rng.choice(sorted(skip)))
        if rng.random() < 0.35:  # often not a date of the series
            others = [begin + rng.randrange(length) * DAY, first - 7 * DAY]
            others += [one["stop"]] if one["stop"] else []
            others += dates[len(real):][:1]
            sources.add(rng.choice(others))
        moves = []
        for source in sorted(sources):
            target, clock = _target(rng, begin, end, source, one, closed, skip, dates), start
            busy = [other for other in series if other["room"] == room["name"]]
            if busy and rng.random() < 0.7:  # onto a booking of another series
                other = rng.choice(busy)
                clock = _beside(rng, other, room["gap"], minutes)
                if held[other["id"]] and rng.random() < 0.7:
                    target = rng.choice(held[other["id"]])
            elif rng.random() < 0.4:
                clock = (start + rng.choice([-60, -20, 20, 60])) % 1440
            moves.append({"date": source.isoformat(), "to_date": target.isoformat(), "to_start": _time(clock)})
        if len(moves) > 1 and rng.random() < 0.4:  # two moved bookings that meet
            moves[0]["to_date"] = moves[-1]["to_date"]
            clock = int(moves[-1]["to_start"][:2]) * 60 + int(moves[-1]["to_start"][3:])
            moves[0]["to_start"] = _time(min(1439, clock + rng.choice([0, 5, 20])))
        rng.shuffle(moves)
        held[name] = [day for day in real if begin <= day <= end and day not in skip and day not in sources]
        one["stop"] = one["stop"].isoformat() if one["stop"] else None
        series.append(one | {"skip": _texts(rng, skip), "moves": moves})
    rng.shuffle(series)
    rng.shuffle(rooms)
    return {"from": begin.isoformat(), "to": end.isoformat(), "closed": _texts(rng, closed), "rooms": rooms,
            "series": series}


def _begin(rng):
    year = rng.randint(2003, 2096)
    if rng.random() < 0.5:  # ends of short months, the turn of the year, changes of the clock
        month, day = rng.choice([(2, 10), (2, 20), (3, 1), (4, 12), (6, 14), (9, 10), (10, 20), (11, 1), (12, 15)])
        return date(year, month, day) + rng.randint(-5, 5) * DAY
    return date(year, 1, 1) + rng.randrange(365) * DAY


def _first(rng, begin, length, every, monthly):
    if not monthly:
        return begin + rng.randint(-10 * every, min(8, length - 1)) * DAY
    month = begin.year * 12 + begin.month - 1 - rng.choice([0, 1, every, every, 2 * every])
    for day in (rng.choice([31, 31, 30, 29, 28, 15, 1, rng.randint(1, 28)]), 28):
        try:
            return date(month // 12, month % 12 + 1, day)
        except ValueError:
            pass


def _hits(series, first, last):
    """The days of the pattern from `first` to `last`, without an end of the series."""
    found = []
    week = first.toordinal() - first.weekday()
    for number in range(first.toordinal(), last.toordinal() + 1):
        day = date.fromordinal(number)
        if series["repeat"] == "monthly":
            if day.day == first.day and ((day.year - first.year) * 12 + day.month - first.month) % series["every"] == 0:
                found.append(day)
        elif day.isoweekday() in series["weekdays"] and (number - week) % (7 * series["every"]) < 7:
            found.append(day)
    return found


def _slot(rng, room, series):
    """A start and a length, often next to an earlier series of the room."""
    minutes = rng.choice([20, 30, 45, 60, 90, 120, 240, 480, 600])
    if rng.random() < 0.1:
        minutes = rng.choice([1, 1000, 1380, 1439, 1440])
    busy = [other for other in series if other["room"] == room["name"]]
    if busy and rng.random() < 0.75:
        return _beside(rng, rng.choice(busy), room["gap"], minutes), minutes
    if rng.random() < 0.6:  # around midnight
        return rng.choice([0, 0, 10, 60, 120, 1320, 1380, 1410, 1439]), minutes
    return rng.randint(16, 80) * 15, minutes


def _beside(rng, other, gap, minutes):
    """A start that overlaps the other booking, or is as near to it as the gap allows, or a minute nearer."""
    start = int(other["start"][:2]) * 60 + int(other["start"][3:])
    return rng.choice([
        start, start + rng.randint(-minutes, other["minutes"]), start - minutes // 2,
        start + other["minutes"] + gap, start + other["minutes"] + gap - 1,
        start - minutes - gap, start - minutes - gap + 1,
    ]) % 1440


def _target(rng, begin, end, source, series, closed, skip, dates):
    """The new day of a moved booking."""
    span = (end - begin).days
    choices = [begin + rng.randint(0, span) * DAY] * 4 + [begin, end, source, source]
    choices += [rng.choice([begin - DAY, end + DAY])]
    inside = [day for day in dates if begin <= day <= end]
    choices += [rng.choice(inside)] * 3 if inside else []
    choices += [rng.choice(sorted(closed))] if closed else []
    choices += [rng.choice(sorted(skip))] if skip else []
    if series["stop"] and begin <= series["stop"] <= end:
        choices += [series["stop"], series["stop"] + rng.randint(0, (end - series["stop"]).days) * DAY] * 2
    return rng.choice(choices)


def _texts(rng, days):
    texts = sorted(day.isoformat() for day in days)
    rng.shuffle(texts)
    return texts


def _time(minute):
    return f"{minute // 60:02}:{minute % 60:02}"
