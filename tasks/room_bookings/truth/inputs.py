"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import date, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _weeks, _months, _crowded, _crowded, _moves, _moves, _together, _extreme])(rng)


def generate_more(rng):
    """Inputs added on 2026-12-28: moves from and to anywhere the spec allows, not only near the period (docs/rules.md)."""
    begin, days, rooms = date(2020, 1, 1) + timedelta(days=rng.randint(0, 2500)), rng.randint(1, 31), _rooms(rng)
    series = []
    for n in range(rng.randint(1, 4)):
        one = _series(rng, begin, days, n, rooms, first=_day(begin, rng.choice([rng.randint(-450, 4), rng.randint(-60, 4), rng.randint(0, 200)])),
                      every=rng.randint(1, 12), times=rng.choice([None, None, rng.randint(1, 200)]),
                      stop=rng.choice([None, None, _day(begin, rng.randint(0, 450))]), skip=[])
        real = _real_dates(one, begin + timedelta(days=450))
        chosen = rng.sample(real, min(len(real), rng.randint(1, 6)))
        chosen += [day for day in {_day(begin, rng.randint(-450, 450)) for _ in range(2)} if day not in chosen and rng.random() < 0.3]
        one["moves"] = [{"date": day, "to_date": _day(begin, rng.choice([rng.randint(0, days - 1)] * 4 + [rng.randint(-450, 450)])),
                         "to_start": rng.choice([one["start"], _time(30 * rng.randint(16, 24))])} for day in sorted(chosen)]
        one["skip"] = sorted(day for day in chosen if rng.random() < 0.1)
        series.append(one)
    return _input(rng, begin, days, rooms, series)


def _real_dates(series, last):
    """Days that fit a series' weekdays or day of the month and its step, up to `last`. `times` and `stop` may still rule them out."""
    first = date.fromisoformat(series["first"])
    monday = first - timedelta(days=first.weekday())
    found = []
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        months = (day.year - first.year) * 12 + day.month - first.month
        if series["repeat"] == "weekly":
            fits = day.isoweekday() in series["weekdays"] and (day - monday).days // 7 % series["every"] == 0
        else:
            fits = day.day == first.day and months % series["every"] == 0
        if fits:
            found.append(day.isoformat())
    return found


def _day(begin, offset):
    return (begin + timedelta(days=offset)).isoformat()


def _time(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def _some_days(rng, begin, low, high, most):
    return [_day(begin, offset) for offset in rng.sample(range(low, high + 1), rng.randint(0, min(most, high - low + 1)))]


def _series(rng, begin, days, number, rooms, **fields):
    """A daily-ish series close to the period, with starts and lengths on a grid of 30 minutes."""
    weekly = rng.random() < 0.8
    series = {
        "id": rng.choice(["", "z", "m"]) + "abcdefghijklmnopqrst"[number],
        "room": rng.choice(rooms)["name"],
        "priority": rng.randint(1, 3),
        "first": _day(begin, rng.randint(-20, 4)),
        "repeat": "weekly" if weekly else "monthly",
        "every": rng.choice([1, 1, 2, 3]),
        "weekdays": rng.sample(range(1, 8), rng.randint(2, 7)) if weekly else [],
        "times": rng.choice([None, None, rng.randint(1, 8)]),
        "stop": rng.choice([None, None, _day(begin, rng.randint(0, days))]),
        "start": _time(30 * rng.randint(16, 24)),
        "minutes": rng.choice([30, 60, 90]),
        "skip": _some_days(rng, begin, -5, days, 3),
        "moves": [],
    }
    series["moves"] = _moved(rng, begin, days, series, rng.randint(0, 2))
    return series | fields


def _moved(rng, begin, days, series, most, low=-5):
    offsets = rng.sample(range(low, days + 6), min(most, days + 6 - low))
    return [{"date": _day(begin, offset), "to_date": _day(begin, offset + rng.choice([-7, -2, -1, 0, 0, 1, 1, 2, 9])),
             "to_start": rng.choice([series["start"], _time(30 * rng.randint(16, 24))])} for offset in offsets]


def _input(rng, begin, days, rooms, series, closed=3):
    return {"from": _day(begin, 0), "to": _day(begin, days - 1), "closed": _some_days(rng, begin, -2, days + 1, closed),
            "rooms": rooms, "series": series}


def _begin(rng):
    return date(2020, 1, 1) + timedelta(days=rng.randint(0, 2500))


def _rooms(rng, most=2):
    names = rng.sample(["oak", "elm", "ash", "yew"], rng.randint(1, most))
    return [{"name": name, "gap": rng.choice([0, 0, 15, 30, 31, 60])} for name in names]


def _mixed(rng):
    """A bit of everything."""
    begin, days, rooms = _begin(rng), rng.randint(1, 14), _rooms(rng, 3)
    return _input(rng, begin, days, rooms, [_series(rng, begin, days, n, rooms) for n in range(rng.randint(0, 5))])


def _weeks(rng):
    """Series every few weeks that begin in the middle of a week and hold several weekdays."""
    begin, days, rooms = _begin(rng), rng.randint(20, 40), _rooms(rng)
    series = [
        _series(rng, begin, days, n, rooms, first=_day(begin, rng.randint(-10, 3)), repeat="weekly", every=rng.randint(2, 4),
                weekdays=rng.sample(range(1, 8), rng.randint(1, 4)), times=rng.choice([None, rng.randint(2, 8)]))
        for n in range(rng.randint(1, 3))
    ]
    return _input(rng, begin, days, rooms, series)


def _months(rng):
    """Monthly series, most of them on the last days of a month."""
    year, rooms = rng.randint(2001, 2097), _rooms(rng)
    begin, days = date(year, rng.randint(1, 12), rng.choice([1, 15, 25])), rng.randint(30, 62)
    series = []
    for n in range(rng.randint(1, 4)):
        first = date(year - 1, rng.choice([1, 3, 8, 10, 12]), rng.choice([31, 31, 30, 29, 5]))
        series.append(_series(
            rng, begin, days, n, rooms, first=first.isoformat(), repeat="monthly", every=rng.choice([1, 1, 2, 3]),
            weekdays=[], times=rng.choice([None, rng.randint(1, 14)]), minutes=rng.choice([60, 600, 1440])))
    return _input(rng, begin, days, rooms, series)


def _crowded(rng):
    """One room and many series at about the same time of day, with equal priorities and gaps that just fit or don't."""
    begin, days = _begin(rng), rng.randint(1, 5)
    rooms = [{"name": "oak", "gap": rng.choice([0, 30, 60])}]
    late = rng.random() < 0.4
    series = [
        _series(rng, begin, days, n, rooms, priority=rng.randint(1, 2), every=1, repeat="weekly", weekdays=[1, 2, 3, 4, 5, 6, 7],
                start=_time(30 * rng.choice([0, 1, 45, 46, 47] if late else range(16, 26))),
                minutes=rng.choice([30, 60, 120, 180, 300]), times=None)
        for n in range(rng.randint(2, 7))
    ]
    return _input(rng, begin, days, rooms, series, closed=1)


def _moves(rng):
    """Moves of real dates: onto closed days, into and out of the period, past `stop`, and of skipped dates."""
    begin, days, rooms = _begin(rng), rng.randint(2, 7), _rooms(rng, 1)
    series = []
    for n in range(rng.randint(1, 4)):
        one = _series(rng, begin, days, n, rooms, priority=rng.randint(1, 2), every=1, repeat="weekly",
                      weekdays=[1, 2, 3, 4, 5, 6, 7], first=_day(begin, rng.randint(-9, 0)),
                      times=rng.choice([None, rng.randint(3, 14)]))
        one["moves"] = _moved(rng, begin, days, one, rng.randint(1, 5), low=-3)
        if rng.random() < 0.4:  # one of the last dates before `stop` moves to `stop` or a little later
            stop = rng.randint(1, days - 1)
            one["stop"], late = _day(begin, stop), _day(begin, stop - rng.randint(1, 2))
            one["moves"] = [move for move in one["moves"] if move["date"] != late]
            one["moves"].append({"date": late, "to_date": _day(begin, stop + rng.randint(0, 1)), "to_start": one["start"]})
        series.append(one)
    return _input(rng, begin, days, rooms, series)


def _together(rng):
    """Several rooms used at the same times, and two dates of a series moved to one day, the earlier date to a later time."""
    begin, days = _begin(rng), rng.randint(3, 7)
    rooms = [{"name": name, "gap": rng.choice([0, 30])} for name in rng.sample(["oak", "elm", "ash"], rng.randint(2, 3))]
    series = []
    for n in range(rng.randint(2, 4)):
        one = _series(rng, begin, days, n, rooms, first=_day(begin, 0), repeat="weekly", every=1, weekdays=[1, 2, 3, 4, 5, 6, 7],
                      times=None, stop=None, skip=[], start=rng.choice(["09:00", "09:30"]), minutes=60)
        early, late = sorted(rng.sample(range(days), 2))
        target = _day(begin, rng.randint(0, days - 1))
        starts = [_time(60 * rng.randint(12, 14) + minute) for minute in (30, 0)]
        one["moves"] = [{"date": _day(begin, offset), "to_date": target, "to_start": start}
                        for offset, start in zip((early, late), starts)]
        series.append(one)
    return _input(rng, begin, days, rooms, series, closed=0)


def _extreme(rng):
    """The longest period and gaps, and dates far apart."""
    begin, rooms = date(rng.choice([2000, 2098]), 1, 1), [{"name": n, "gap": rng.choice([0, 120])} for n in ("oak", "elm")]
    begin += timedelta(days=rng.randint(0, 60))
    days = 62
    series = [
        _series(rng, begin, days, n, rooms, first=_day(begin, rng.choice([0, 1, 300]) if begin.year < 2001 else -rng.choice([0, 900])),
                every=rng.choice([1, 12]), times=rng.choice([None, 1, 200]), stop=None, priority=rng.choice([1, 9]),
                minutes=rng.choice([1, 720, 1440]), start=rng.choice(["00:00", "23:59", "12:00"]))
        for n in range(rng.choice([0, 1, 6]))
    ]
    for one in series:
        one["skip"], one["moves"] = [], _moved(rng, begin, days, one, 5, low=10)
    return _input(rng, begin, days, rooms, series) | {"closed": []}
