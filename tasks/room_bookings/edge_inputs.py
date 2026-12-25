"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- no series; a period of one day
- a booking on the first and on the last day of the period, and one on the day before or after it
- a booking on a closed day
- a weekly series with a weekday earlier in the week than `first`, also with `every` above 1
- a weekly series whose `first` is not on one of its weekdays
- a monthly series on day 29, 30 or 31 over a month without that day, also with `times`
- a series date on `stop`, and one on the day before; `stop` not after `first`; `stop` and `times` together
- `times` used up within the period, also with a skipped date among them or with dates before the period
- a skipped date that is also moved; a skip or move for a day that is not a date of the series
- a booking moved to its own day and start; moved to `stop` or later; moved out of the period, into it, to a closed day
- bookings exactly `gap` minutes apart, and one minute less; gap 0 with one booking ending as the next starts
- a booking that runs past midnight into the next day's booking, also from the day before the period
- 1 and 1440 minutes; starts 00:00 and 23:59
- equal priority: a moved booking against one that was not, and two series
- one series with two bookings at the same time
- a refused booking that would have been in the way of another one
- a booking that clashes with two granted ones
- bookings in different rooms with the same day and start
"""
from datetime import date, timedelta

DAY = timedelta(days=1)


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    begin = rng.choice([date(2024, 1, 29), date(2025, 2, 24), date(2027, 12, 27), date(2025, 4, 28)])
    begin += rng.choice([0, 0, 7, 21]) * DAY + rng.randint(0, 6) * DAY
    days = rng.choice([1, 7, 7, 8, 14, 14, 21, 35, 35, 62])
    end = begin + (days - 1) * DAY
    period = [begin + n * DAY for n in range(days)]
    closed = set(rng.sample(period, min(days - 1, rng.choice([0, 0, 1, 2]))))
    weekdays = {begin.isoweekday(), rng.choice([begin, end]).isoweekday(), rng.randint(1, 7)}
    rooms, anchors = [], {}
    usual = rng.choice([0, 540, 600, 1380, 1439])
    for name in rng.sample(["oak", "elm", "ash"], rng.choice([1, 1, 2, 3])):
        gap = rng.choice([0, 0, 1, 15, 120])
        rooms.append({"name": name, "gap": gap})
        anchors[name] = (usual if rng.random() < 0.8 else 480, rng.choice([1, 30, 60, 90, 90, 1440]), gap)
    many = 0 if rng.random() < 0.04 else rng.randint(12, 16) if rng.random() < 0.06 else rng.randint(3, 7)
    plan = {"begin": begin, "end": end, "closed": closed, "weekdays": weekdays}
    series = [_series(rng, plan, name, anchors) for name in rng.sample("abcdefghijklmnopqrst", many)]
    closed = [day.isoformat() for day in closed] + ([(end + DAY).isoformat()] if rng.random() < 0.2 else [])
    rng.shuffle(closed)
    return {"from": begin.isoformat(), "to": end.isoformat(), "closed": closed, "rooms": rooms, "series": series}


def _series(rng, plan, name, anchors):
    begin, end = plan["begin"], plan["end"]
    room = rng.choice(list(anchors))
    minutes = rng.choice([1, 30, 45, 60, 60, 60, 90, 120, 1440])
    start, later = _slot(rng, anchors[room], minutes)
    first = begin + rng.choice([-28, -15, -14, -9, -8, -7, -6, -3, -1, 0, 0, 1]) * DAY
    repeat, every = rng.choice(["weekly", "weekly", "weekly", "monthly"]), rng.choice([1, 1, 1, 2, 2, 3])
    weekdays = []
    if repeat == "weekly":
        weekdays = {(day - 1 + later) % 7 + 1 for day in plan["weekdays"]}
        weekdays = rng.sample(sorted(weekdays), rng.choice([len(weekdays), rng.randint(1, len(weekdays))]))
        if rng.random() < 0.15:
            weekdays = list(range(7, 0, -1))
    elif rng.random() < 0.5:  # a day that some months don't have, 0 to 3 months before the period
        first = date(begin.year, begin.month, 1) - DAY
        while first.day < 31 and rng.random() < 0.6:
            first = first.replace(day=1) - DAY
        first = first.replace(day=rng.randint(29, first.day) if first.day > 28 else first.day)
    dates = _dates(first, repeat, every, weekdays)
    inside = [day for day in dates if begin <= day <= end]

    times = stop = None
    if rng.random() < 0.35:
        times = min(200, dates.index(rng.choice(inside)) + 1) if inside else rng.randint(1, 5)
    if rng.random() < 0.35:
        stop = rng.choice(inside) + rng.choice([0, 0, 1]) * DAY if inside else end
        if rng.random() < 0.12:
            stop = first - rng.choice([0, 1]) * DAY
    likely = [day for day in dates[:times] if begin - 7 * DAY <= day <= end + 7 * DAY and (stop is None or day < stop)]
    skip = set(rng.sample(likely, min(len(likely), rng.choice([0, 0, 1, 2]))))
    moved = set(rng.sample(likely, min(len(likely), rng.choice([0, 0, 1, 2, 3]))))
    if skip and rng.random() < 0.3:
        moved.add(min(skip))
    if rng.random() < 0.15:
        skip.add(first - DAY)
    if rng.random() < 0.15:
        moved.add(rng.choice([first - DAY, stop or end + DAY]))

    moves = []
    for day in sorted(moved):
        targets = [day, day, day + DAY, day - DAY, begin, end, begin - DAY, end + DAY, *sorted(plan["closed"])]
        targets += [stop, stop] if stop and begin <= stop <= end else []
        targets += rng.sample(inside, 1) * 2 if inside else []
        at = rng.choice([start, start, start, _slot(rng, anchors[room], minutes)[0], 0, 1439])
        moves.append({"date": day.isoformat(), "to_date": rng.choice(targets).isoformat(), "to_start": _clock(at)})
    rng.shuffle(moves)
    return {
        "id": name, "room": room, "priority": rng.choice([5, 5, 5, 5, 1, 9]), "first": first.isoformat(),
        "repeat": repeat, "every": every, "weekdays": weekdays, "times": times,
        "stop": stop and stop.isoformat(), "start": _clock(start), "minutes": minutes,
        "skip": [day.isoformat() for day in sorted(skip, reverse=True)], "moves": moves,
    }


def _slot(rng, anchor, minutes):
    """A start on an edge of the room's usual booking, and by how many days it is later."""
    at, length, gap = anchor
    start = rng.choice([
        at, at, at + length + gap, at + length + gap, at + length + gap - 1, at - minutes - gap, at - minutes - gap + 1,
        at + length // 2,
    ])
    return start % 1440, start // 1440


def _dates(first, repeat, every, weekdays):
    """The dates of a series in its first 200 days, without its ends."""
    monday = first - (first.isoweekday() - 1) * DAY
    result = []
    for day in (first + n * DAY for n in range(200)):
        months = (day.year - first.year) * 12 + day.month - first.month
        if repeat == "monthly" and day.day == first.day and months % every == 0:
            result.append(day)
        if repeat == "weekly" and day.isoweekday() in weekdays and (day - monday).days // 7 % every == 0:
            result.append(day)
    return result


def _clock(minute):
    return f"{minute // 60:02}:{minute % 60:02}"
