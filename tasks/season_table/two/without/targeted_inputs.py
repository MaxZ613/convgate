"""Small seasons: equal results, ties, disqualifications, a cut-off day on an event."""
from datetime import date, timedelta

NAMES = ["a", "al", "alan", "b", "ben", "bo", "cy", "dora", "ed", "eve", "finn", "gus", "hal", "ian", "z", "zoe"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.01:
        return _season(rng, [], ["z"], 2)
    if kind < 0.05:
        names = sorted({"".join(rng.choice("abcxyz") for _ in range(rng.randint(1, 12))) for _ in range(rng.randint(14, 30))})
        return _season(rng, _days(rng, rng.randint(12, 28)), names, rng.randint(3, 12))
    return _season(rng, _days(rng, rng.randint(4, 9)), rng.sample(NAMES, rng.randint(4, 7)), rng.choice((1, 2, 2, 3, 3, 4, 5, 7, 9)))


def _days(rng, count):
    first = date(rng.randint(2001, 2098), rng.randint(1, 12), rng.randint(1, 28))
    return [first + timedelta(days=d) for d in sorted(rng.sample(range(count * rng.choice((2, 4, 12))), count))]


def _season(rng, days, names, best):
    cut = _cut(rng, days)
    out, ties = rng.choice((0.05, 0.15, 0.25)), rng.choice((0.1, 0.3, 0.5))
    chance = {name: out for name in names}
    if rng.random() < 0.6:
        chance[rng.choice(names)] = rng.choice((0.6, 0.8, 1))
    early, late = [d for d in days if d <= cut], [d for d in days if d > cut]
    twins = rng.sample(names, 2) if len(names) > 1 and rng.random() < 0.75 else None
    if twins:
        for name in twins:
            chance[name] = 0.08
    events = []
    for side in (early, late):
        rng.shuffle(side)
        while side:
            places = _places(rng, names, chance, ties)
            events.append((side.pop(), places))
            if twins and side:
                swap = dict(zip(twins, reversed(twins)))
                events.append((side.pop(), {swap.get(name, name): place for name, place in places.items()}))
    if events and rng.random() < 0.08:
        events[rng.randrange(len(events))][1].clear()
    rng.shuffle(events)
    return {
        "events": [{"day": day.isoformat(), "results": _shuffled(rng, places)} for day, places in events],
        "points": _points(rng, len(names)),
        "best": best,
        "half_until": cut.isoformat(),
        "min_starts": max(0, len(days) - rng.randint(0, 4)) if rng.random() < 0.6 else rng.randint(0, 2),
    }


def _cut(rng, days):
    if not days:
        return date(2024, 2, 29)
    kind = rng.random()
    if kind < 0.7:
        return rng.choice(days[:-1] or days)
    if kind < 0.85:
        return rng.choice(days) + timedelta(days=rng.choice((-1, 1)))
    return days[0] - timedelta(days=9) if kind < 0.95 else days[-1] + timedelta(days=9)


def _places(rng, names, chance, ties):
    starters = [name for name in names if rng.random() < 0.88]
    rng.shuffle(starters)
    places, place, taken = {}, 1, 0
    for name in starters:
        if rng.random() < chance[name]:
            places[name] = None
            continue
        if rng.random() >= ties:
            place = taken + 1
        taken += 1
        places[name] = place
    return places


def _shuffled(rng, places):
    results = [{"player": name, "place": place} for name, place in places.items()]
    rng.shuffle(results)
    return results


def _points(rng, players):
    count = min(30, rng.randint(1, players + 2) if rng.random() < 0.3 else rng.randint(2, max(2, players - 1)))
    top = rng.choice((4, 7, 12, 12, 25, 25, 100, 1000))
    points = sorted((rng.randint(0 if rng.random() < 0.2 else 1, top) for _ in range(count)), reverse=True)
    kind = rng.random()
    if kind < 0.4 and count > 1:
        points[0] = points[1]
    elif kind < 0.55 and count > 1:
        points[0] = points[1] + points[1] % 2
    elif kind < 0.57:
        points = [0] * count
    return points
