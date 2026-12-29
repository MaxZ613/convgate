"""Truth inputs: mostly a few hours of reports close to a limit or a month's end. No grader sees them."""
from datetime import datetime, timedelta
from math import gcd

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


def _whole_share(rng):
    """The availability of a month or of the whole report is a whole number of thousandths of a percent before any rounding, with some
    down time. For half of the inputs a common float formula lands just below that number."""
    slips = rng.random() < 0.5
    while True:
        first, months = _month(rng), rng.choice([1, 1, 1, 2, 3])
        borders = _borders(first, months)  # all times here are minutes since `first`
        planned = []  # at most one window in a month
        for low, high in zip(borders, borders[1:]):
            if rng.random() < 0.4:
                size = rng.choice([30, 60, 240, 480, 1440, 2880])
                begin = rng.randrange(low, high - size, 30)
                planned.append((begin, begin + size))
        month = rng.randrange(months)
        low, high = (0, borders[-1]) if rng.random() < 0.5 else borders[month : month + 2]
        excused = [(a, b) for a, b in planned if low <= a < high]
        service = high - low - sum(b - a for a, b in excused)
        step = service // gcd(service, 100_000)
        most = min(service - 1, rng.choice([3000, 20_000, 45_000]))
        downs = [down for down in range(step, most + 1, step) if not slips or _floats_wrong(service, down)]
        if downs:
            break

    down = rng.choice(downs)
    parts = min(rng.choice([1, 1, 2, 4]), down)
    cuts = [0, *sorted(rng.sample(range(1, down), parts - 1)), down]
    before = sorted(rng.randint(0, service - down) for _ in range(parts))  # the service time without an outage before each part
    gap = rng.choice([0, 1, 10, 60])
    if any(0 < b - a <= gap for a, b in zip(before, before[1:])):  # two parts would be joined, which adds down time
        gap = 0
    quorum, reports = rng.choice([1, 1, 2]), []
    for n in range(parts):
        begin, end = low + before[n] + cuts[n], low + before[n] + cuts[n + 1]
        for a, b in excused:  # excused minutes are not down, so what lies after them moves on
            begin += b - a if begin >= a else 0
            end += b - a if end > a else 0
        reports += _outage(rng, first + timedelta(minutes=begin), first + timedelta(minutes=end), quorum, gap)
    if high - low < borders[-1] and rng.random() < 0.7:  # another month has an outage too
        other = borders[rng.choice([n for n in range(months) if n != month])]
        reports += _outage(rng, *_span(first, other + rng.randint(5000, 20_000), rng.randint(1, 3000)), quorum, gap)
    if quorum == 2 and rng.random() < 0.5:  # one probe alone
        reports.append(_report("c", first + timedelta(minutes=rng.randint(0, 30_000)), rng.randint(1, 600)))
    windows = [_planned(rng, *_span(first, a, b - a), 24) for a, b in planned]
    if rng.random() < 0.3:  # announced a minute too late
        begin, end = _span(first, rng.randint(2000, 30_000), 600)
        windows.append({"start": _text(begin), "end": _text(end), "announced": _text(begin - timedelta(minutes=1439))})
    shortest = min(b - a for a, b in zip(cuts, cuts[1:]))
    return _input(rng, first, reports, windows, months=months, quorum=quorum, join_gap=gap,
                  min_length=rng.choice([0, min(shortest, 30)]), allowance=rng.choice([2880, 50_000]))


def _floats_wrong(service, down):
    """Does one of three common formulas fall below the result, which is a whole number?"""
    up = service - down
    return min(int(up / service * 100_000), int((1 - down / service) * 100_000), int(up / service * 100 * 1000)) < up * 100_000 // service


def _borders(first, months):
    """Where each month begins and the last one ends, in minutes since `first`."""
    begins = [first]
    for _ in range(months):
        begins.append(_next(begins[-1]))
    return [(begin - first) // timedelta(minutes=1) for begin in begins]


def _span(first, begin, minutes):
    return first + timedelta(minutes=begin), first + timedelta(minutes=begin + minutes)


def _planned(rng, start, end, notice):
    """A window that was announced in time, now and then at the last moment."""
    early = notice * 60 + rng.choice([0, 1, 60, rng.randint(0, 20_000)])
    return {"start": _text(start), "end": _text(end), "announced": _text(start - timedelta(minutes=early))}


def _outage(rng, start, end, quorum, gap):
    """Reports of `quorum` probes that make one incident from `start` up to but not including `end`."""
    reports, time = [], start
    while time < end:
        left = (end - time) // timedelta(minutes=1)
        size, skip = rng.choice([WEEK, rng.randint(1000, WEEK)]), rng.choice([0, rng.randint(0, gap)])  # join_gap closes `skip`
        if size + skip >= left:
            size, skip = min(left, WEEK), 0
        reports += [_report("abc"[probe], time, size) for probe in range(quorum)]
        time += timedelta(minutes=size + skip)
    return reports


def _planned_month(rng):
    """One month of the report, or two, is maintenance from beginning to end and so has no service time. The others have some."""
    first, months = _month(rng), rng.choice([2, 2, 3, 4, 6, 12])
    borders, notice = _borders(first, months), rng.choice([0, 24, 72])
    full = rng.sample(range(months), 2 if months > 3 and rng.random() < 0.4 else 1)
    windows, reports, quorum = [], [], rng.choice([1, 1, 2])
    for month in full:
        time = borders[month] - rng.choice([0, 0, 0, 600])
        while time < borders[month + 1]:
            size = rng.choice([WEEK, WEEK, rng.randint(5 * 1440, WEEK)])
            if rng.random() < 0.7:  # often exactly to the end of the month
                size = min(size, borders[month + 1] - time)
            windows.append(_planned(rng, *_span(first, time, size), notice))
            time += size
            if time < borders[month + 1]:  # sometimes the next one overlaps
                time -= rng.choice([0, 0, 60])
        if rng.random() < 0.6:  # down at one of its ends, or inside
            place = rng.choice([borders[month], borders[month + 1], borders[month] + rng.randint(1, 40_000)])
            reports += _outage(rng, *_span(first, place - rng.randint(0, 300), rng.randint(301, 900)), quorum, 0)
    for _ in range(rng.choice([0, 1, 1, 2, 5])):
        place, size = rng.randrange(borders[-1]), rng.choice([1, 60, 447, 3000, rng.randint(1, 20_000)])
        reports += _outage(rng, *_span(first, place, size), quorum, 0)
    for _ in range(rng.choice([0, 0, 1, 4])):
        windows.append(_window(rng, first + timedelta(minutes=rng.randrange(borders[-1])), rng.randint(1, 1500), notice))
    longest = max(borders[month + 1] - borders[month] for month in full)
    return _input(rng, first, reports, windows, months=months, quorum=quorum, notice=notice, allowance=rng.choice([longest, 44_640, 50_000]))


def _decades(rng):
    """Reports from the first years of the calendar and from the last, so that a list with a cell for every minute between them is
    too big. The months of the report are anywhere, and some windows are far away too."""
    quorum, notice = rng.choice([1, 1, 2, 3]), rng.choice([0, 24])
    first = rng.choice([FIRST, datetime(2099, 12, 1), datetime(rng.randint(2000, 2098), rng.randint(1, 12), 1)])
    months = 1 if first.year == 2099 else rng.choice([1, 2, 12])
    early = rng.choice([FIRST, FIRST + timedelta(minutes=rng.randint(0, 4 * 365 * 1440))])
    late = rng.choice([LAST, LAST - timedelta(minutes=rng.randint(0, 4 * 365 * 1440))])
    most = rng.choice([10, 1440, WEEK])
    size = rng.randint(1, most)
    places = [(early, size), (late - timedelta(minutes=size - 1), size)]
    for _ in range(rng.choice([0, 1, 3, 60 // quorum - 2])):
        begin = rng.choice([first + timedelta(minutes=rng.randint(-1000, 40_000 * months)), early, late])
        size = rng.randint(1, most)
        begin += timedelta(minutes=rng.choice([0, rng.randint(-20_000, 20_000)]))
        places.append((min(max(begin, FIRST), LAST - timedelta(minutes=size)), size))
    reports = [_report("abc"[probe], begin, size) for begin, size in places for probe in range(quorum)]
    windows = []
    for _ in range(rng.choice([0, 1, 3, 30])):
        begin = rng.choice([first, first, early, late]) + timedelta(minutes=rng.randint(-1000, 40_000))
        size = rng.randint(1, most)
        windows.append(_window(rng, min(max(begin, FIRST), LAST - timedelta(minutes=size)), size, notice))
    return _input(rng, first, reports, windows, months=months, quorum=quorum, notice=notice)


GAPS = [("whole_share", 150, _whole_share), ("planned_month", 150, _planned_month), ("decades", 20, _decades)]
