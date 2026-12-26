"""Allowed inputs that put many rules of spec.md to work at once."""
from datetime import date, datetime, timedelta

NAMES = ("zoe", "ana", "mia", "ben", "yan", "cleo", "x", "dan", "eva", "will", "finn", "gina", "hugo", "annabellelee", "b")
DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    people = rng.sample(NAMES, rng.randint(8, 12) if large else rng.choice((2, 3, 3, 3, 4, 4, 5, 6)))
    turn_days = rng.choice((1, 1, 1, 2, 2, 3, 4, 7, 7, 14 if large else 5))
    turns = rng.randint(20, 60 if turn_days < 4 else 25) if large else rng.randint(5, max(6, min(14, 42 // turn_days)))
    if rng.random() < 0.03:
        turns = rng.randint(1, 2)
    handover = rng.choice(("00:00", "00:00", "00:00", "00:00", "09:00", "08:00", "17:30", "12:20", "23:59", "00:01", "23:15"))
    first_day = _first_day(rng, turn_days * turns)
    start = datetime.fromisoformat(f"{first_day.isoformat()}T{handover}")
    end = start + turns * turn_days * DAY
    report = _report(rng, start, end, turn_days)
    days_off = _days_off(rng, people, first_day, turn_days, turns, handover == "00:00")
    return {
        "people": people,
        "first_day": first_day.isoformat(),
        "handover": handover,
        "turn_days": turn_days,
        "turns": turns,
        "days_off": days_off,
        "swaps": _swaps(rng, turns),
        "covers": _covers(rng, people, start, end, turn_days, report, days_off),
        "report": {"start": _text(report[0]), "end": _text(report[1])},
    }


def _first_day(rng, days):
    """Often shortly before a new year, a leap day, or the last Sundays of March and October and their neighbours."""
    year = rng.randint(2001, 2097)
    kind = rng.random()
    if kind < 0.15:
        special = date(year, 12, 31)
    elif kind < 0.3:
        special = date(year // 4 * 4, 2, 29) if year >= 2004 else date(2004, 2, 29)
    elif kind < 0.6:
        special = date(year, rng.choice((3, 11)), 1) + rng.randint(0, 13) * DAY
    else:
        return date(year, 1, 1) + rng.randint(0, 364) * DAY
    return special - rng.randint(0, min(days, 12)) * DAY


def _days_off(rng, people, first_day, turn_days, turns, at_midnight):
    off = set()

    def add(person, turn, edge=0.5):
        if rng.random() < edge:
            day = turn * turn_days + rng.choice((0, turn_days, turn_days - 1))
        else:
            day = turn * turn_days + rng.randrange(turn_days)
        off.add((person, day))

    style = rng.random()
    crowded = 0 if style < 0.08 else 0.3 if style < 0.75 else 0.5
    for turn in range(turns):
        if rng.random() >= crowded:
            continue
        kind = rng.random()
        if kind < 0.35:
            away = people
        elif kind < 0.65:
            away = rng.sample(people, len(people) - 1)
        else:
            away = rng.sample(people, rng.randint(1, max(1, len(people) - 2)))
        if turn == 0 and 0.2 < kind < 0.5:
            away = people[:-1]
        for person in away:
            add(person, turn, 0.5 if at_midnight else 0.25)
    if crowded:
        for _ in range(rng.randint(1, 4)):
            add(rng.choice(people), rng.randrange(turns), 0.8)
        if rng.random() < 0.3:
            off.add((rng.choice(people), rng.choice((-1, turns * turn_days, turns * turn_days + 1))))
    rows = [{"person": person, "date": (first_day + day * DAY).isoformat()} for person, day in sorted(off)]
    rng.shuffle(rows)
    return rows[:200]


def _swaps(rng, turns):
    if turns < 2 or rng.random() < 0.45:
        return []
    some = rng.sample(range(1, turns + 1), min(turns, rng.randint(2, 6)))
    return [rng.sample(some if rng.random() < 0.7 else range(1, turns + 1), 2) for _ in range(rng.randint(1, 7))]


def _report(rng, start, end, turn_days):
    kind = rng.random()
    if kind < 0.45:
        return start, end
    total = (end - start) // MINUTE
    if kind < 0.57:
        length = rng.choice((60, 90, 600, 1440, 2000, 2880))
        length = min(length, total)
        a = rng.randint(0, total - length)
        if rng.random() < 0.6:
            midnight = start.replace(hour=0, minute=0) + rng.randint(0, total // 1440) * DAY
            a = min(max((midnight - start) // MINUTE, 0), total - length)
        return start + a * MINUTE, start + (a + length) * MINUTE
    part = min(total // 3, turn_days * 2880)
    a = rng.randint(0, part) if rng.random() < 0.8 else 0
    b = total - rng.randint(0, part) if rng.random() < 0.8 else total
    return start + a * MINUTE, start + b * MINUTE


def _covers(rng, people, start, end, turn_days, report, days_off):
    if rng.random() < 0.15:
        return []
    midnights = [m for m in _midnights(start, end) if m.weekday() in (0, 5)] or [start]
    handovers = [start + n * turn_days * DAY for n in range((end - start) // (turn_days * DAY) + 1)]
    lengths = (1, 7, 25, 40, 60, 61, 95, 150, 270, 480, 725, 1440)
    rows = []
    for _ in range(rng.choice((1, 2, 3, 3, 4, 5, 8))):
        length = rng.choice(lengths) * MINUTE
        kind = rng.random()
        if rows and kind < 0.45:
            other = rng.choice(rows)
            a = rng.choice((other[2], other[1] - length, other[1] + (other[2] - other[1]) // 2 // MINUTE * MINUTE,
                            other[1] - length // 2 // MINUTE * MINUTE))
        elif kind < 0.6:
            a = rng.choice(midnights) - rng.choice((0 * MINUTE, 0 * MINUTE, length, 20 * MINUTE))
        elif kind < 0.75:
            a = rng.choice(handovers) - rng.choice((0 * MINUTE, length, 35 * MINUTE))
        elif kind < 0.85:
            a = rng.choice(report) - rng.choice((0 * MINUTE, length, 10 * MINUTE))
        else:
            a = start + rng.randint(0, (end - start) // MINUTE) * MINUTE
            if rng.random() < 0.2:
                length = rng.randint(1, 3) * turn_days * DAY
        person = rng.choice(people)
        if days_off and rng.random() < 0.15:
            off = rng.choice(days_off)
            person, a = off["person"], datetime.fromisoformat(off["date"]) + rng.randrange(1440) * MINUTE
        rows.append((person, a, a + length))
    return [{"person": person, "start": _text(a), "end": _text(b)} for person, a, b in rows]


def _midnights(start, end):
    day = start.replace(hour=0, minute=0)
    while day < end:
        yield day
        day += DAY


def _text(time):
    return time.isoformat(timespec="minutes")
