"""One allowed input at a time, for the graders. Every choice is made through `rng`."""
from datetime import datetime, timedelta

NAMES = ("ana", "ben", "cleo", "dan", "eva", "finn", "gina", "hugo", "a", "ab", "b", "zoe", "ida", "maximiliana", "yan", "an")
DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)


def generate(rng):
    large = rng.random() < 0.04
    if large:
        size, turn_days, turns = rng.randint(6, 12), rng.randint(1, 14), rng.randint(25, 60)
    else:
        size = rng.choice([2, 3, 3, 3, 4, 4, 5, 7])
        turn_days = rng.choice([1, 1, 1, 2, 2, 2, 3, 3, 4, 7])
        turns = rng.choice([1, 2, 4]) if rng.random() < 0.06 else rng.randint(6, 13)
    people = rng.sample(NAMES, size)
    first_day = _first_day(rng)
    handover = rng.choice([0, 0, 0, 1, 1439, 540, 720, 60 * rng.randint(1, 23), rng.randint(1, 1439), 15 * rng.randint(1, 95)])
    first = first_day + timedelta(minutes=handover)
    starts = [first + n * turn_days * DAY for n in range(turns + 1)]
    days_off = _days_off(rng, people, starts)
    report = _report(rng, starts)
    return {
        "people": people,
        "first_day": first_day.date().isoformat(),
        "handover": first.strftime("%H:%M"),
        "turn_days": turn_days,
        "turns": turns,
        "days_off": days_off,
        "swaps": _swaps(rng, turns),
        "covers": _covers(rng, people, starts, report),
        "report": {"start": _text(report[0]), "end": _text(report[1])},
    }


def _first_day(rng):
    year = rng.choice([2000, 2023, 2024, 2024, 2025, rng.randint(2001, 2096)])
    month, day = rng.choice([(2, 24), (12, 24), (rng.randint(1, 12), rng.randint(1, 28)), (rng.randint(1, 12), rng.randint(1, 28))])
    return datetime(year, month, day) + rng.randint(0, 5) * DAY


def _days_off(rng, people, starts):
    turns, off = len(starts) - 1, set()

    def block(person, turn):
        first, last = starts[turn].date(), (starts[turn + 1] - MINUTE).date()
        span = (last - first).days
        off.add((person, first + rng.choice([0, span, rng.randint(0, span), rng.randint(0, span)]) * DAY))

    turn, crowd = 0, rng.choice([0.1, 0.25, 0.4])
    while turn < turns:
        run = 1
        if rng.random() < crowd:
            able = rng.sample(people, rng.choice([0, 1, 1, min(2, len(people) - 1)]))
            if turn == 0 and rng.random() < 0.5:
                able = people[-1:]
            run = rng.choice([1, 1, 2, 2, 3])
            for t in range(turn, min(turn + run, turns)):
                for person in people:
                    if person not in able:
                        block(person, t)
        turn += run
    for _ in range(rng.randint(1, 2 + turns // 3)):
        block(rng.choice(people), rng.randrange(turns))
    # the date on which a turn ends, and the dates around the rota
    for _ in range(rng.randint(0, 3)):
        off.add((rng.choice(people), rng.choice(starts).date() + rng.choice([-1, 0, 0]) * DAY))
    rows = [{"person": person, "date": date.isoformat()} for person, date in sorted(off) if date.year >= 2000]
    rng.shuffle(rows)
    return rows[:200]


def _swaps(rng, turns):
    if turns == 1:
        return []
    swaps = []
    for _ in range(rng.choice([0, 1, 1, 2, 2, 3, 4, 6])):
        if swaps and rng.random() < 0.5:
            one = rng.choice(rng.choice(swaps))
            other = rng.choice([turn for turn in range(1, turns + 1) if turn != one])
            pair = [one, other]
        elif rng.random() < 0.3:
            one = rng.randint(1, turns - 1)
            pair = [one, one + 1]
        else:
            pair = rng.sample(range(1, turns + 1), 2)
        rng.shuffle(pair)
        swaps.append(pair)
    return swaps


def _report(rng, starts):
    first, last = starts[0], starts[-1]
    total = (last - first) // MINUTE
    kind = rng.random()
    if kind < 0.3:
        return first, last
    if kind < 0.92:
        edge = min(total // 3, 2 * 1440)
        start, end = first + rng.randint(0, edge) * MINUTE, last - rng.randint(0, edge) * MINUTE
        if rng.random() < 0.3:
            end = max(end.replace(hour=0, minute=0), start + MINUTE)
        return start, end
    length = rng.choice([1, 29, 61, 600, 1440, 2880, 4000])
    length = min(length, total)
    start = first + rng.randint(0, total - length) * MINUTE
    return start, start + length * MINUTE


def _covers(rng, people, starts, report):
    covers = []
    marks = [*starts, *report]
    for _ in range(rng.choice([0, 1, 2, 3, 3, 4, 5, 6])):
        kind = rng.random()
        if covers and kind < 0.45:
            _, a, b = rng.choice(covers)
            middle = a + rng.randint(0, (b - a) // MINUTE) * MINUTE
            start = rng.choice([b, b, a, middle, middle])
        elif kind < 0.7:
            start = rng.choice(marks)
        elif kind < 0.8:
            start = rng.choice(marks).replace(hour=0, minute=0)
        else:
            start = starts[0] + rng.randint(-600, (starts[-1] - starts[0]) // MINUTE) * MINUTE
        length = rng.choice([1, 20, 30, 45, 60, 90, rng.randint(1, 600), rng.randint(1, 1440), 1440, rng.randint(1000, 4000)])
        if rng.random() < 0.3:
            end = start
            start = end - length * MINUTE
        else:
            end = start + length * MINUTE
        if start.year < 2000:
            continue
        person = rng.choice(covers)[0] if covers and rng.random() < 0.4 else rng.choice(people)
        covers.append((person, start, end))
    return [{"person": person, "start": _text(a), "end": _text(b)} for person, a, b in covers]


def _text(time):
    return time.isoformat(timespec="minutes")
