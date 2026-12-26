"""Targeted inputs for room_bookings: few rooms, times on a coarse grid, dates near the ends of the period and of months."""
from datetime import date, timedelta

NAMES = ["oak", "elm", "ash", "yew", "fir", "bay", "box", "fig", "gum", "nut"]
LETTERS = "abcdefghijklmnopqrstuvwxyz"
# First days of periods that hold month ends, short months, a leap day or a change of year.
STARTS = [(2024, 1, 29), (2024, 2, 26), (2025, 1, 31), (2025, 2, 24), (2025, 3, 30), (2025, 5, 31), (2025, 8, 30),
          (2025, 10, 31), (2024, 12, 28), (2027, 12, 30), (2023, 12, 31), (2026, 6, 29)]


def generate(rng):
    begin = date(*rng.choice(STARTS)) if rng.random() < 0.7 else date(2024, 1, 1) + timedelta(rng.randint(0, 1400))
    length = rng.choice([1, 2, 7, 14, 31, 45, 57, 60, 61, 62, 62])
    end = begin + timedelta(length - 1)
    large = rng.random() < 0.08
    names = rng.sample(NAMES, rng.randint(6, 10) if large else rng.choice([1, 1, 2, 3]))
    rooms = [{"name": name, "gap": rng.choice([0, 15, 15, 30, 60, 120])} for name in names]
    ids = rng.sample([a + b for a in LETTERS for b in LETTERS], 20)
    count = rng.randint(14, 20) if large else rng.randint(4, 7)
    base = rng.choice([0, 8 * 60, 12 * 60, 21 * 60])
    series = [_series(rng, ids[i], rng.choice(names), begin, end, base) for i in range(count)]

    likely = [begin, end] + [_day(m[key]) for s in series for m in s["moves"] for key in ("date", "to_date")]
    closed = {rng.choice(likely) for _ in range(rng.choice([0, 0, 1, 2, 3]))}
    closed |= {begin + timedelta(rng.randint(-2, length + 1)) for _ in range(rng.choice([0, 0, 1, 3]))}
    closed = [str(day) for day in sorted(closed)]
    rng.shuffle(closed)
    return {"from": str(begin), "to": str(end), "closed": closed, "rooms": rooms, "series": series}


def _day(text):
    return date.fromisoformat(text)


def _time(rng, base):
    minute = (base + rng.choice([0, 0, 15, 30, 30, 45, 60, 60, 90, 120, 180, 239])) % 1440
    return f"{minute // 60:02}:{minute % 60:02}"


def _series(rng, name, room, begin, end, base):
    repeat = rng.choice(["weekly", "weekly", "monthly"])
    every = rng.choice([1, 1, 2, 2, 3, 5]) if repeat == "weekly" else rng.choice([1, 1, 1, 2, 3, 12])
    first = begin + timedelta(rng.choice([rng.randint(-40, 10), rng.randint(-7, 7), rng.randint(0, (end - begin).days)]))
    if repeat == "monthly" and rng.random() < 0.6:
        while first.day < 29:
            first -= timedelta(1)
    weekdays = rng.sample(range(1, 8), rng.choice([1, 2, 3, 4, 7])) if repeat == "weekly" else []
    # Days that may be dates of the series: the right weekday or day of the month, from a little before `first` on.
    days = [first + timedelta(i) for i in range(-10, (end - first).days + 20)]
    days = [d for d in days if (d.isoweekday() in weekdays if weekdays else d.day == first.day)] or [first]
    inside = [d for d in days if max(first, begin) <= d <= end] or days
    stop = rng.choice([None, None, None, rng.choice(inside), rng.choice(inside) + timedelta(rng.randint(-1, 2))])
    skip = {rng.choice(inside if rng.random() < 0.7 else days) for _ in range(rng.choice([0, 0, 1, 2, 4]))}
    start = _time(rng, base)
    moves = []
    for day in {str(rng.choice(inside if rng.random() < 0.6 else days)) for _ in range(rng.choice([0, 1, 2, 3, 5]))}:
        goal, at = rng.choice([
            (_day(day), start),
            (_day(day), _time(rng, base)),
            (_day(day) + timedelta(rng.choice([-7, -1, 1, 7])), _time(rng, base)),
            (rng.choice(inside), start),
            (rng.choice(inside), _time(rng, base)),
            (rng.choice([begin, end]), _time(rng, base)),
            (rng.choice([begin - timedelta(1), end + timedelta(1)]), _time(rng, base)),
            (begin + timedelta(rng.randint(0, (end - begin).days)), _time(rng, base)),
        ])
        moves.append({"date": day, "to_date": str(goal), "to_start": at})
    moves.sort(key=lambda move: move["date"])
    skip = [str(day) for day in sorted(skip)]
    rng.shuffle(skip)
    rng.shuffle(moves)
    return {
        "id": name, "room": room, "priority": rng.choice([1, 2, 5, 5, 5, 9]), "first": str(first), "repeat": repeat,
        "every": every, "weekdays": weekdays, "times": rng.choice([None, None, None, 1, 2, 3, 5, 9, 20]),
        "stop": str(stop) if stop else None, "start": start,
        "minutes": rng.choice([15, 30, 45, 60, 60, 90, 120, 180, 240, 300, 1440]), "skip": skip, "moves": moves,
    }
