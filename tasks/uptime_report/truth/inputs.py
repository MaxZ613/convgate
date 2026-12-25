"""Truth inputs: mostly a few hours of reports close to a limit or a month's end. No grader sees them."""
from datetime import datetime, timedelta

FIRST, LAST = datetime(2000, 1, 1), datetime(2099, 12, 31, 23, 59)  # the times an input may hold
WEEK = 7 * 1440


def generate(rng):
    """One input. `rng` is a random.Random."""
    kinds = [_mixed] * 4 + [_joins] * 4 + [_month_ends] * 3 + [_windows] * 4 + [_long] * 1
    return rng.choice([_extreme] if rng.random() < 0.02 else kinds)(rng)


def _text(time):
    return min(LAST, max(FIRST, time)).strftime("%Y-%m-%d %H:%M")


def _report(probe, start, minutes):
    """A report that covers `minutes` minutes."""
    return {"probe": probe, "start": _text(start), "end": _text(start + timedelta(minutes=minutes - 1))}


def _window(rng, start, minutes, notice):
    """Announced around the last moment that is early enough."""
    late = rng.choice([0, 0, 0, 1, -1, 60, -60, -1440, rng.randint(0, 600)])
    announced = min(start, start - timedelta(minutes=notice * 60 - late))
    return {"start": _text(start), "end": _text(start + timedelta(minutes=minutes)), "announced": _text(announced)}


def _month(rng):
    """The first minute of some month, and often of one with an unusual neighbour."""
    return datetime(rng.randint(2001, 2098), rng.choice([1, 2, 2, 3, 12, rng.randint(1, 12)]), 1)


def _next(month):
    return (month + timedelta(days=31)).replace(day=1)


def _input(rng, first, reports, windows, **fields):
    rng.shuffle(reports)
    rng.shuffle(windows)
    data = {
        "first_month": first.strftime("%Y-%m"), "months": rng.choice([1, 1, 2, 3]), "reports": reports, "quorum": 1,
        "join_gap": rng.choice([0, 1, 5, 10]), "min_length": rng.choice([0, 1, 2, 5, 15]), "maintenance": windows,
        "notice": 24, "allowance": rng.choice([0, 30, 60, 120, 50000]),
    }
    return data | fields


def _mixed(rng):
    """Reports of a few probes close together, with windows among them."""
    first, notice = _month(rng), rng.choice([0, 1, 24, 72])
    base = first + timedelta(minutes=rng.choice([-60, 0, 3000, rng.randint(0, 40000)]))
    names = ["ash", "birch", "cedar", "doum"][: rng.randint(1, 4)]
    reports = [_report(rng.choice(names), base + timedelta(minutes=rng.randint(0, 240)), rng.randint(1, 60))
               for _ in range(rng.randint(0, 14))]
    windows = [_window(rng, base + timedelta(minutes=rng.randint(-30, 240)), rng.randint(1, 90), notice)
               for _ in range(rng.randint(0, 4))]
    return _input(rng, first, reports, windows, quorum=rng.choice([1, 2, 2, 3]), notice=notice)


def _joins(rng):
    """Stretches whose distance is close to join_gap and whose length is close to min_length."""
    first, gap, shortest = _month(rng), rng.choice([0, 1, 3, 10, 30]), rng.choice([0, 1, 2, 5, 20, 45])
    quorum = rng.choice([1, 1, 2, 3])
    time = first + timedelta(minutes=rng.choice([-20, 0, 500, rng.randint(0, 40000)]))
    reports, begun = [], time
    for _ in range(rng.randint(1, 7)):
        size = max(1, rng.choice([1, 2, shortest - 1, shortest, shortest // 2, rng.randint(1, 30)]))
        for probe in range(quorum):
            reports.append(_report("abcd"[probe], time, size + rng.choice([0, 0, probe])))
        if rng.random() < 0.3:
            reports.append(_report("a", time, size))
        time += timedelta(minutes=size + max(0, rng.choice([0, gap - 1, gap, gap, gap + 1, 2 * gap + 3, 90])))
    windows = [_window(rng, begun + timedelta(minutes=rng.randint(0, 60)), rng.randint(1, 60), 24)
               for _ in range(rng.choice([0, 0, 1]))]
    return _input(rng, first, reports, windows, quorum=quorum, join_gap=gap, min_length=shortest)


def _month_ends(rng):
    """Incidents and windows across the ends of months, those of the whole report included."""
    first, months = _month(rng), rng.randint(1, 3)
    shortest, reports, windows, border = rng.choice([0, 5, 30, 60]), [], [], first
    for _ in range(months + 1):
        for _ in range(rng.choice([0, 1, 1, 2])):
            before, after = rng.randint(0, 50), rng.randint(0, 50)
            reports.append(_report("a", border - timedelta(minutes=before), max(1, before + after)))
        if rng.random() < 0.5:
            before = rng.randint(0, 90)
            windows.append(_window(rng, border - timedelta(minutes=before), before + rng.randint(1, 90), 24))
        border = _next(border)
    return _input(rng, first, reports, windows, months=months, min_length=shortest,
                  allowance=rng.choice([0, 20, 40, 60, 50000]))


def _windows(rng):
    """Several windows, apart and overlapping, around the allowance, with an outage in each of them."""
    first, notice, allowance = _month(rng), rng.choice([0, 1, 24, 48, 720]), rng.choice([15, 30, 60, 100])
    reports, windows = [], []
    time = first + timedelta(minutes=rng.choice([-30, 0, rng.randint(0, 30000)]))
    for _ in range(rng.randint(1, 5)):
        size = rng.choice([allowance, allowance // 2, allowance - 1, allowance + 1, rng.randint(1, 120)])
        windows.append(_window(rng, time, max(1, size), notice))
        if rng.random() < 0.4:
            windows.append(_window(rng, time + timedelta(minutes=rng.randint(0, size)), rng.randint(1, 60), notice))
        for _ in range(rng.choice([0, 1, 1, 2])):
            start = time + timedelta(minutes=rng.choice([0, size, size - 1, rng.randint(-20, size)]))
            reports.append(_report(rng.choice("ab"), start, rng.choice([1, 10, 40, rng.randint(1, 90)])))
        time += timedelta(minutes=size + rng.choice([0, 1, 30, 1440]))
    return _input(rng, first, reports, windows, notice=notice, allowance=allowance)


def _long(rng):
    """Outages of hours to days, in months of different length."""
    first, months = _month(rng), rng.randint(1, 4)
    reports = [_report(rng.choice("ab"), first + timedelta(minutes=rng.randint(-2000, 44640 * months)),
                       rng.randint(1, 5000)) for _ in range(rng.randint(1, 4))]
    windows = [_window(rng, first + timedelta(minutes=rng.randint(-500, 44640 * months)), rng.randint(1, 1500), 24)
               for _ in range(rng.randint(0, 3))]
    return _input(rng, first, reports, windows, months=months, quorum=rng.choice([1, 1, 2]))


def _extreme(rng):
    """The ends of the calendar, a month of maintenance, the biggest sizes, and nothing at all."""
    kind = rng.choice(["nothing", "all planned", "all down", "many"])
    first = rng.choice([FIRST, datetime(2099, 12, 1), datetime(2028, 2, 1)])
    if kind == "nothing":
        return _input(rng, first, [], [], months=1 if first.year == 2099 else 12)
    weeks = [first + timedelta(days=7 * i) for i in range(5)]
    if kind == "all planned":
        windows = [{"start": _text(week), "end": _text(week + timedelta(days=7)), "announced": _text(FIRST)}
                   for week in weeks if week + timedelta(days=7) <= LAST]
        return _input(rng, first, [_report("a", first, 30)], windows, months=1, notice=0,
                      allowance=rng.choice([40320, 41759, 41760, 50000]))
    if kind == "all down":
        reports = [_report("a", week, WEEK) for week in weeks]
        return _input(rng, first, reports, [], months=1)
    reports = [_report("abcdefghijkl"[i % 12], first + timedelta(minutes=rng.randint(0, 3000)), rng.randint(1, 1440))
               for i in range(60)]
    windows = [_window(rng, first + timedelta(minutes=rng.randint(0, 4000)), rng.randint(1, 600), 0) for _ in range(30)]
    return _input(rng, first, reports, windows, months=1, quorum=10, join_gap=rng.choice([0, 1440]),
                  min_length=rng.choice([0, 1440]), notice=0)
