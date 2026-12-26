"""Targeted inputs for the on-call rota: crowded days off, vacant turns, chained swaps, touching and overlapping covers."""
from datetime import datetime, timedelta

NAMES = ("zoe", "ana", "mia", "ben", "yan", "cleo", "dan", "eva", "finn", "gina", "hugo", "b", "maximilianus")
DAY, MINUTE = timedelta(days=1), timedelta(minutes=1)


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.03
    size = rng.randint(7, 12) if large else rng.choice([2, 3, 3, 4, 4, 5, 6])
    turn_days = rng.randint(1, 2) if large else rng.choice([1, 1, 1, 2, 2, 3, 4, 7, 14])
    turns = rng.randint(25, 60) if large else rng.choice([1, 2, 3] + [size + 2, size + 3, size + 4, 2 * size + 1, 2 * size + 2] * 4)
    people = rng.sample(NAMES, size)
    clock = rng.choice([0, 0, 0, 1, 1439, 540, 1050, rng.randrange(1440), rng.randrange(1440)])
    first = datetime(2001, 1, 1) + rng.randrange(35000) * DAY + clock * MINUTE
    length = turn_days * DAY
    last = first + turns * length

    off, vacant = _days_off(rng, people, first, length, turns)
    report = _report(rng, first, last)
    return {
        "people": people,
        "first_day": first.date().isoformat(),
        "handover": first.strftime("%H:%M"),
        "turn_days": turn_days,
        "turns": turns,
        "days_off": [{"person": person, "date": date} for person, date in off],
        "swaps": _swaps(rng, size, turns, vacant),
        "covers": _covers(rng, people, first, length, turns, report),
        "report": {"start": _text(report[0]), "end": _text(report[1])},
    }


def _days_off(rng, people, first, length, turns):
    """Shuffled (person, date) pairs, and the numbers of the turns that everybody has off."""
    off, vacant = set(), []
    density = rng.choice([0.05, 0.12, 0.25])
    empty = rng.sample(range(turns), min(turns, rng.choice([0, 1, 1, 2]))) if turns > 2 else []
    for turn in range(turns):
        start = first + turn * length
        dates = _dates(start, start + length)
        inner = dates[1:-1] or dates[-1:]
        if turn in empty:
            vacant.append(turn + 1)
            date = rng.choice(inner)
            spared = rng.choice(people) if rng.random() < 0.3 else None
            off |= {(person, date) for person in people if person != spared}
        else:
            chance = [0.6 if turn == 0 and place == 0 else density for place in range(len(people))]
            off |= {(person, rng.choice(dates)) for person, c in zip(people, chance) if rng.random() < c}
    if rng.random() < 0.3:
        off.add((rng.choice(people), (first - DAY).date().isoformat()))
    if rng.random() < 0.3:
        off.add((rng.choice(people), (first + turns * length).date().isoformat()))
    off = sorted(off)
    rng.shuffle(off)
    return off[:180], vacant


def _dates(start, end):
    day, dates = start.replace(hour=0, minute=0), []
    while day < end:
        dates.append(day.date().isoformat())
        day += DAY
    return dates


def _swaps(rng, size, turns, vacant):
    swaps = []
    if turns < 2:
        return swaps
    for _ in range(rng.choice([0, 1, 2, 2, 3, 4])):
        used = [turn for swap in swaps for turn in swap]
        a = rng.choice(used) if used and rng.random() < 0.4 else rng.randint(1, turns)
        near = [a + step for step in (1 - size, size - 1, size + 1, -size - 1, 1, 2) if 1 <= a + step <= turns]
        chance = rng.random()
        if vacant and chance < 0.25:
            b = rng.choice(vacant)
        elif near and chance < 0.7:
            b = rng.choice(near)
        else:
            b = rng.randint(1, turns)
        if a != b:
            swaps.append([a, b] if rng.random() < 0.5 else [b, a])
    return swaps


def _covers(rng, people, first, length, turns, report):
    start, end = report
    covers = []

    def add(a, b, person=None):
        if a < b:
            covers.append((person or rng.choice(people), a, b))

    def inside():
        return start + rng.randrange((end - start) // MINUTE) * MINUTE

    for _ in range(rng.choice([0, 1, 1, 2, 2])):
        kind = rng.random()
        if kind < 0.35:
            a = first + rng.randint(0, turns) * length - rng.randint(0, 200) * MINUTE
        elif kind < 0.65:
            a = inside().replace(hour=0, minute=0) - rng.randint(0, 200) * MINUTE
        else:
            a = inside()
        b = a + rng.choice([rng.randint(1, 90), rng.randint(60, 600), rng.randint(300, 1500)]) * MINUTE
        add(a, b)
        person = covers[-1][0]
        others = [name for name in people if name != person]
        middle = a + rng.randrange((b - a) // MINUTE) * MINUTE
        more = rng.random()
        if more < 0.3:
            add(middle, b + rng.randint(0, 300) * MINUTE, rng.choice(others))
        elif more < 0.55:
            add(a - rng.randint(0, 300) * MINUTE, middle, rng.choice(others))
        elif more < 0.7:
            add(b, b + rng.randint(1, 300) * MINUTE, person)
        elif more < 0.8:
            add(a - rng.randint(1, 100) * MINUTE, b + rng.randint(1, 100) * MINUTE, rng.choice(others))
    if rng.random() < 0.1:
        add(first - 3 * DAY, first - 2 * DAY)
    if rng.random() < 0.1:
        add(end - rng.randint(1, 100) * MINUTE, end + 2 * DAY)
    return [{"person": person, "start": _text(a), "end": _text(b)} for person, a, b in covers]


def _report(rng, first, last):
    total = (last - first) // MINUTE
    kind = rng.random()
    if kind < 0.6:
        return first, last
    if kind < 0.9:
        return first + rng.randint(0, total // 5) * MINUTE, last - rng.randint(0, total // 5) * MINUTE
    a = rng.randrange(total)
    return first + a * MINUTE, first + min(total, a + rng.randint(1, 4000)) * MINUTE


def _text(time):
    return time.isoformat(timespec="minutes")
