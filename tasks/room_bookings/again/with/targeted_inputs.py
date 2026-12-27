"""Small crowded inputs: bookings that touch, meet across midnight, move, end or start on the days that matter."""
from datetime import date, timedelta

DAY = timedelta(days=1)
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def generate(rng):
    begin = _begin(rng)
    length = rng.choice([2, 10, 14, 17, 21, 21, 28, 28, 35, 42] if rng.random() < 0.95 else [62])
    end = begin + (length - 1) * DAY
    rooms = [{"name": name, "gap": rng.choice([0, 0, 1, 10, 15, 30, 45, 60, 120])}
             for name in _names(rng, rng.choice([1, 1, 2, 2, 3]))]
    gaps = {room["name"]: room["gap"] for room in rooms}
    levels = rng.sample(range(1, 10), 2)
    calm = min(levels) if rng.random() < 0.55 else 0  # series of this priority get no moves
    base = rng.choice([rng.randint(0, 120), rng.randint(480, 900), rng.randint(1200, 1439)])
    series, slots = [], []
    for name in _names(rng, rng.randint(4, 9) if length > 2 else rng.randint(8, 14)):
        room = rooms[0]["name"] if rng.random() < 0.65 else rng.choice(rooms)["name"]
        minutes = rng.choice([rng.randint(1, 60), rng.randint(30, 180), rng.randint(30, 180), rng.randint(200, 720), 1440])
        start = _near(rng, slots, room, gaps[room], minutes, base)
        slots.append((room, start, minutes))
        series.append(_series(rng, name, room, rng.choice(levels), start, minutes, begin, end))
    closed = set()
    for one in series:
        if rng.random() < 0.2:
            closed.add(rng.choice(_some_days(one, begin - DAY, end + DAY) or [begin - DAY]))
    if rng.random() < 0.3:
        closed.add(begin + rng.randint(-3, length + 3) * DAY)
    for one in series:
        _exceptions(rng, one, slots, gaps[one["room"]], begin, end, closed, one["priority"] != calm)
    closed = [day.isoformat() for day in closed]
    closed.sort()
    rng.shuffle(closed)
    return {"from": begin.isoformat(), "to": end.isoformat(), "closed": closed, "rooms": rooms, "series": series}


def _begin(rng):
    year = rng.choice([2004, 2015, 2020, 2021, 2024, 2024, 2026, 2027, 2028, 2032, 2060])
    around = rng.choice([(1, 1), (1, 28), (2, 20), (3, 1), (3, 8), (4, 28), (10, 28), (12, 20), (12, 28),
                         (rng.randint(1, 12), rng.randint(1, 28))])
    return date(year, *around) + rng.randint(-8, 4) * DAY


def _names(rng, count):
    names = []
    while len(names) < count:
        name = "".join(rng.choice(LETTERS) for _ in range(rng.choice([1, 2, 3, 3, 4])))
        if name not in names:
            names.append(name)
    return names


def _clock(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def _near(rng, slots, room, gap, minutes, base):
    """A start that just touches, just misses or equals an earlier slot of the room, also around midnight."""
    same = [slot for slot in slots if slot[0] == room]
    if not same or rng.random() < 0.15:
        return (base + rng.randint(-90, 90)) % 1440
    _, start, length = rng.choice(same)
    off = rng.choice([0, 0, -1, 1])
    return rng.choice([start + length + gap + off, start - gap - minutes + off, start, start,
                       start + rng.randint(-60, 60), start + length // 2]) % 1440


def _months_on(day, months):
    """The same day of the month some months on, or None."""
    month = day.year * 12 + day.month - 1 + months
    try:
        return date(month // 12, month % 12 + 1, day.day)
    except ValueError:
        return None


def _all_days(one, last):
    """The days the repeat rule gives, without an end."""
    first = date.fromisoformat(one["first"])
    if one["repeat"] == "monthly":
        found = [_months_on(first, step) for step in range(0, 40, one["every"])]
        return [day for day in found if day and day <= last]
    found, week = [], first - first.weekday() * DAY
    while week <= last:
        found += [week + (number - 1) * DAY for number in sorted(one["weekdays"])]
        week += 7 * one["every"] * DAY
    return [day for day in found if first <= day <= last]


def _some_days(one, low, high):
    return [day for day in _all_days(one, high) if day >= low]


def _series(rng, name, room, priority, start, minutes, begin, end):
    length = (end - begin).days + 1
    weekly = rng.random() < 0.72
    every = rng.choice([1, 1, 2, 2, 3] if weekly else [1, 1, 1, 2, 3, 5])
    inside = begin + rng.randrange(length) * DAY
    if weekly:
        first = inside + rng.randint(-6, 3) * DAY - 7 * every * rng.choice([0, 0, 1, 1, 2, 5]) * DAY
        weekdays = rng.sample(range(1, 8), rng.choice([1, 2, 2, 3, 4]))
        if rng.random() < 0.5 and inside.isoweekday() not in weekdays:
            weekdays[0] = inside.isoweekday()
    else:
        ends = [begin + i * DAY for i in range(length) if (begin + i * DAY).day >= 29]
        target = rng.choice(ends) if ends and rng.random() < 0.6 else inside
        first = _months_on(target, -every * rng.choice([0, 1, 1, 2, 3])) or target
        weekdays = []
    one = {"id": name, "room": room, "priority": priority, "first": first.isoformat(),
           "repeat": "weekly" if weekly else "monthly", "every": every, "weekdays": weekdays,
           "times": None, "stop": None, "start": _clock(start), "minutes": minutes, "skip": [], "moves": []}
    days = _all_days(one, end)
    late = [i for i, day in enumerate(days) if day >= begin]
    how = rng.random()
    if late and how < 0.45:
        one["times"] = max(1, rng.choice(late) + rng.choice([0, 1, 1]))
    if late and 0.35 < how < 0.75:
        one["stop"] = (days[rng.choice(late)] + rng.choice([0, 0, 0, 1]) * DAY).isoformat()
    return one


def _exceptions(rng, one, slots, gap, begin, end, closed, may_move):
    length = (end - begin).days + 1
    first = date.fromisoformat(one["first"])
    every_day = _all_days(one, end + 40 * DAY)
    stop = date.fromisoformat(one["stop"]) if one["stop"] else None
    days = [day for day in every_day if stop is None or day < stop][:one["times"]]
    after = every_day[len(days):][:3]
    seen = [day for day in days if begin - 10 * DAY <= day <= end + 10 * DAY]
    skip, moved = set(), set()
    if days and rng.random() < 0.45:
        skip.add(rng.choice(rng.choice([days, seen or days])))
    if rng.random() < 0.2:
        skip.add(rng.choice(after or [first - DAY]))
    if may_move and rng.random() < 0.8:
        for _ in range(rng.choice([1, 2, 2, 3])):
            if seen and rng.random() < 0.75:
                moved.add(rng.choice(seen))
            else:
                moved.add(rng.choice([first - rng.randint(1, 7) * DAY, *after, *sorted(skip),
                                      begin + rng.randrange(length) * DAY]))
    if skip and moved and rng.random() < 0.25:
        moved.add(min(skip))
    meet = None
    for day in sorted(moved):
        targets = [day, begin, end, begin + rng.randrange(length) * DAY, begin + rng.randrange(length) * DAY]
        targets += [other for other in (*seen, *sorted(skip)) if begin <= other <= end]
        targets += [other for other in (stop, begin - DAY, end + DAY, *sorted(closed)[:1]) if other]
        if stop and stop < end:
            targets += [stop + rng.randint(0, (end - stop).days) * DAY] * 3
        to_date = rng.choice(targets)
        start = one["start"]
        if rng.random() < 0.7:
            start = _clock(_near(rng, slots, one["room"], gap, one["minutes"], 600))
        if meet and rng.random() < 0.5:  # two moves of a series that meet, the later date first
            to_date, minute = meet
            start = _clock(max(0, minute - rng.randint(0, one["minutes"])))
        meet = to_date, int(start[:2]) * 60 + int(start[3:])
        one["moves"].append({"date": day.isoformat(), "to_date": to_date.isoformat(), "to_start": start})
        if rng.random() < 0.1:
            skip.add(to_date)
    one["skip"] = sorted(day.isoformat() for day in skip)
    rng.shuffle(one["skip"])
    rng.shuffle(one["moves"])
