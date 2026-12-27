"""Inputs with equal results, shared ranks, a cut-off on an event day, many disqualifications and dropped results."""
from datetime import date, timedelta

FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.05:
        players, count = _names(rng, rng.randint(12, 30)), rng.randint(12, 30)
    elif kind < 0.07:
        players, count = _names(rng, 3), rng.randint(0, 2)
    else:
        players, count = _names(rng, rng.randint(5, 9)), rng.randint(4, 9)
    days = _days(rng, count)
    absent, out = rng.choice([0.1, 0.2, 0.35]), rng.choice([0.05, 0.1, 0.2])
    often_out = rng.choice(players) if rng.random() < 0.5 else None
    pairs = _pairs(rng, players)
    events = [{"day": day, "results": _results(rng, pairs, absent, out, often_out)} for day in days]
    if rng.random() < 0.05 and events:
        rng.choice(events)["results"] = []
    rng.shuffle(events)
    if rng.random() < 0.8:
        best = rng.randint(1, max(1, min(30, count * 2 // 3)))
    else:
        best = rng.randint(1, 30)
    typical = max(0, round(count * (1 - absent)))
    return {"events": events, "points": _points(rng), "best": best, "half_until": _cutoff(rng, days),
            "min_starts": min(30, max(0, typical + rng.choice([-3, -2, -1, -1, 0, 0, 1])))}


def _names(rng, count):
    names = set()
    while len(names) < count:
        if names and rng.random() < 0.3:
            name = rng.choice(sorted(names)) + rng.choice("abz")
        else:
            name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 6)))
        names.add(name[:12])
    names = sorted(names)
    rng.shuffle(names)
    return names


def _days(rng, count):
    day = date(rng.choice([2000, 2019, 2023, 2024, 2098]), rng.randint(1, 12), rng.randint(2, 28))
    days = []
    for _ in range(count):
        days.append(day.isoformat())
        day += timedelta(days=rng.choice([1, 1, 2, 7, 20, 45]))
    return days


def _cutoff(rng, days):
    if not days:
        return "2024-06-30"
    if rng.random() < 0.2:
        place = rng.choice([0, len(days) - 1])
    else:
        place = rng.randrange(len(days))
    moved = date.fromisoformat(days[place]) + timedelta(days=rng.choice([0, 0, 0, 0, -1, 1]))
    return min(max(moved, FIRST), LAST).isoformat()


def _points(rng):
    size = rng.choice([1, 2, 3, 4, 5, 6, 8, 10])
    top = rng.choice([3, 6, 9, 15, 25, 100, 1000])
    values = sorted((rng.randint(0, top) for _ in range(size)), reverse=True)
    if rng.random() < 0.45:  # the first places earn the same
        flat = rng.randint(2, 4)
        values = [values[0]] * flat + values[1:]
    if rng.random() < 0.1:
        values += [0] * rng.randint(1, 3)
    if values[0] == 0:
        values[0] = 1
    return values


def _pairs(rng, players):
    """Players in twos who often finish together, and the others on their own."""
    units, rest = [], list(players)
    for _ in range(rng.randint(1, max(1, len(rest) // 3))):
        units.append([rest.pop(), rest.pop()])
    return units + [[player] for player in rest]


def _results(rng, units, absent, out, often_out):
    order, results = [], []
    always = {unit[0] for unit in units[::2] if len(unit) == 2}  # these pairs share every place
    for unit in units:
        if rng.random() < absent:
            continue
        inseparable, unit = unit[0] in always, list(unit)
        rng.shuffle(unit)
        if len(unit) == 2 and not inseparable and rng.random() < 0.05:
            unit.pop()
        if rng.random() < (0.6 if often_out in unit else out):
            results += [{"player": player, "place": None} for player in unit]
        else:
            order.append((unit, inseparable))
    rng.shuffle(order)
    place = taken = 0
    for unit, inseparable in order:
        together = inseparable or rng.random() < 0.6
        for i, player in enumerate(unit):
            tied = together if i else rng.random() < 0.15
            if not (tied and taken):
                place = taken + 1
            taken += 1
            results.append({"player": player, "place": place})
    rng.shuffle(results)
    return results
