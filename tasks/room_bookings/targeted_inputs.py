"""Inputs for room_bookings, made to sit on the edges of the rules of spec.md."""
from datetime import date, timedelta

IDS = ["b", "aa", "ab", "z", "ba", "c", "yoga", "chess", "zz", "a", "m", "club"]


def clock(n):
    n %= 1440
    return f"{n // 60:02}:{n % 60:02}"


def month_later(day, months):
    """The same day of a later month, or None if that month doesn't have it."""
    n = day.year * 12 + day.month - 1 + months
    try:
        return date(n // 12, n % 12 + 1, day.day)
    except ValueError:
        return None


def generate(rng):
    if rng.random() < 0.2:
        begin = date(rng.randint(2001, 2097), *rng.choice([(1, 1), (12, 20), (2, 10), (1, 25)]))
    else:
        begin = date(2001, 1, 1) + timedelta(rng.randrange(35000))
    length = rng.choice([rng.randint(12, 30), rng.randint(25, 45), 62])
    end = begin + timedelta(length - 1)

    def inside():
        return begin + timedelta(rng.randrange(length))

    closed = {str(inside()) for _ in range(rng.randint(0, 3))}
    rooms = [{"name": name, "gap": rng.choice([0, 0, 1, 10, 15, 30, 30, 120])} for name in rng.sample(["hall", "attic", "gym", "b"], rng.randint(2, 3))]
    used = rooms[:2]
    series = []
    base = {room["name"]: rng.choice([0, 480, 600, 1080, 1290, 1380, 1410]) for room in rooms}
    for name in rng.sample(IDS, rng.randint(7, 10)):
        room = rng.choice(used)
        minutes = rng.choice([1, 30, 45, 60, 60, 90, 90, 120, 180, 300, 600, 1440])
        # starts are whole lengths and gaps apart, so that bookings touch, or miss each other by a minute
        start = base[room["name"]] + rng.choice([0, 0, 30, 60, 90, -30, minutes + room["gap"], -minutes - room["gap"], 60 + room["gap"],
                                                 60 + room["gap"] - 1, 90 + room["gap"], -60 - room["gap"] + 1, 720])
        first = begin + timedelta(rng.choice([rng.randint(-30, 5), rng.randint(-10, 10), rng.randint(0, length - 1)]))
        weekly = rng.random() < 0.72
        every, weekdays = rng.choice([1, 2, 2, 2, 3]) if weekly else rng.choice([1, 1, 1, 2]), []
        if weekly:
            weekdays = rng.sample(range(1, 8), rng.choice([1, 2, 2, 3, 4]))
            if rng.random() < 0.6 and first.isoweekday() not in weekdays:
                weekdays[0] = first.isoweekday()
            found = [day for day in (first + timedelta(n) for n in range(100)) if day.isoweekday() in weekdays and
                     (day - first + timedelta(first.weekday())).days // 7 % every == 0]
        else:
            if rng.random() < 0.35:
                while first.day < 29:
                    first += timedelta(1)
            found = [day for day in (month_later(first, n * every) for n in range(5)) if day]
        near = [day for day in found if day >= begin] or found
        stop = times = None
        if rng.random() < 0.5:
            stop = rng.choice([rng.choice(near[:6]), rng.choice(near[:6]), rng.choice(near[:6]) + timedelta(1), inside()])
        if rng.random() < 0.35:
            times = rng.randint(1, 8)
        live = [day for day in near if stop is None or day < stop][:8] or near[:1]
        skip = {day for day in live if rng.random() < 0.15}
        if rng.random() < 0.3:
            skip.add(rng.choice([inside(), stop or first]))
        moves = {}
        for day in live:
            if rng.random() < (0.6 if day in skip else 0.25):
                target = rng.choice([day, day, day + timedelta(1), day - timedelta(1), inside(), inside(), rng.choice(near[:8]),
                                     (stop or day) + timedelta(rng.randint(0, 4)), end, end + timedelta(1), begin])
                moves[day] = target, rng.choice([start, start, start + 30, start + minutes + room["gap"], base[room["name"]], start - 60])
        for _ in range(rng.choice([0, 0, 1, 2])):  # for days that may not be dates of the series
            day = rng.choice([stop or inside(), first - timedelta(1), first, inside(), first - timedelta(7)])
            moves.setdefault(day, (inside(), start))
        moves = [{"date": str(day), "to_date": str(to), "to_start": clock(at)} for day, (to, at) in moves.items()]
        rng.shuffle(moves)
        skip = [str(day) for day in sorted(skip)]
        rng.shuffle(skip)
        series.append({"id": name, "room": room["name"], "priority": rng.choice([2, 5, 5, 5, 9]), "first": str(first),
                       "repeat": "weekly" if weekly else "monthly", "every": every, "weekdays": weekdays, "times": times,
                       "stop": stop and str(stop), "start": clock(start), "minutes": minutes, "skip": skip, "moves": moves})
    closed = sorted(closed)
    rng.shuffle(closed)
    return {"from": str(begin), "to": str(end), "closed": closed, "rooms": rooms, "series": series}
