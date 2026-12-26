"""Small, crowded rotas: few people, many days off, swaps that share turns, short covers that overlap."""
from datetime import datetime, timedelta

DAY = 1440
HANDOVERS = (0, 0, 0, 0, 1, 1439, 1410, 540, 720)


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    large = rng.random() < 0.05
    people = _names(rng, rng.randint(6, 12) if large else rng.choice((2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 6)))
    turn_days = rng.randint(1, 14) if large else rng.choice((1, 1, 1, 2, 2, 2, 3, 4, 7))
    turns = rng.randint(20, 60) if large else 1 if rng.random() < 0.02 else rng.randint(4, 9 if turn_days > 3 else 14)
    handover = rng.choice(HANDOVERS) if rng.random() < 0.7 else rng.randrange(DAY)
    midnight = datetime(2023, 11, 1) + timedelta(days=rng.randint(0, 500))
    if rng.random() < 0.05:
        midnight = datetime(rng.choice((2001, 2050, 2096)), 2, 1) + timedelta(days=rng.randint(0, 27))
    first = midnight + timedelta(minutes=handover)
    length, total = turn_days * DAY, turn_days * turns * DAY
    report = _report(rng, handover, length, total)
    return {
        "people": people,
        "first_day": midnight.date().isoformat(),
        "handover": first.strftime("%H:%M"),
        "turn_days": turn_days,
        "turns": turns,
        "days_off": _days_off(rng, people, midnight, handover, turn_days, turns),
        "swaps": _swaps(rng, turns),
        "covers": [{"person": person} | _period(first, a, b)
                   for person, a, b in _covers(rng, people, handover, length, total, report)],
        "report": _period(first, *report),
    }


def _names(rng, n):
    names = []
    while len(names) < n:
        name = "".join(rng.choice("abcxyz") for _ in range(rng.choice((1, 2, 3, 3, 4, 12))))
        if name not in names:
            names.append(name)
    return names


def _report(rng, handover, length, total):
    """Minutes since the first turn starts."""
    if total <= 30 * DAY and rng.random() < 0.4:
        return 0, total
    if rng.random() < 0.15:  # short, around a midnight or a change of turn
        middle = rng.choice((rng.randrange(0, total, length), rng.randrange(0, total, DAY) + DAY - handover))
        start = max(0, min(middle, total) - rng.randint(1, 200))
        return start, min(total, start + rng.randint(2, 600))
    size = min(total, rng.randint(2 * DAY, 20 * DAY))
    start = rng.choice((0, rng.randint(0, total - size)))
    end = start + size
    if rng.random() < 0.3:  # end at a midnight
        end = max(start + 1, end - (end + handover) % DAY)
    return start, end


def _days_off(rng, people, midnight, handover, turn_days, turns):
    off = set()
    for _ in range(rng.choice((0, 1, 2, 3, 4, 5, 6))):
        turn = rng.randrange(turns)
        day = turn * turn_days + rng.choice((0, turn_days - 1, turn_days, rng.randint(0, turn_days)))
        spared = rng.choice((0, 1, 1, 2, len(people) - 1, len(people) - 1))
        for person in rng.sample(people, max(1, len(people) - spared)):
            off.add((person, day))
    for _ in range(rng.randint(0, 3)):
        off.add((rng.choice(people), rng.randint(0, turn_days * turns + 1)))
    off = sorted(off)
    rng.shuffle(off)
    return [{"person": person, "date": (midnight + timedelta(days=day)).date().isoformat()} for person, day in off[:100]]


def _swaps(rng, turns):
    swaps = []
    if turns < 2 or rng.random() < 0.4:
        return swaps
    for _ in range(rng.randint(1, 6)):
        a = rng.choice(rng.choice(swaps)) if swaps and rng.random() < 0.6 else rng.randint(1, turns)
        near = [b for b in range(a - 3, a + 4) if b != a and 1 <= b <= turns]
        b = rng.choice(near) if rng.random() < 0.7 else rng.choice([b for b in range(1, turns + 1) if b != a])
        swaps.append([a, b])
    return swaps


def _covers(rng, people, handover, length, total, report):
    covers = []
    start, end = report
    for _ in range(rng.choice((0, 1, 2, 3, 4, 5, 6, 7))):
        size = rng.choice((rng.randint(1, 59), rng.randint(1, 59), rng.randint(60, 700), 60 * rng.randint(1, 12)))
        if rng.random() < 0.08:
            size = length
        kind = rng.random()
        if covers and kind < 0.35:  # overlaps or touches an earlier one
            _, a, b = rng.choice(covers)
            a = rng.choice((b, a - size, a, b - size, (a + b) // 2, a - size // 2))
        elif kind < 0.55:  # around a change of turn
            a = rng.randrange(0, total + 1, length) - rng.choice((0, size, size // 2))
        elif kind < 0.65:  # around a midnight
            a = rng.randrange(0, total + 1, DAY) - handover - rng.choice((0, size, size // 2))
        elif kind < 0.75:  # around an edge of the report
            a = rng.choice((start, end)) - rng.choice((0, size, size // 2))
        else:
            a = rng.randrange(start, end)
        covers.append((rng.choice(people[:2] if rng.random() < 0.3 else people), a, a + size))
    return covers


def _period(first, a, b):
    return {
        "start": (first + timedelta(minutes=a)).isoformat(timespec="minutes"),
        "end": (first + timedelta(minutes=b)).isoformat(timespec="minutes"),
    }
