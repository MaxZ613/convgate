"""Small seasons with many equal results, ties, disqualifications and limits that are hit exactly."""
from datetime import date, timedelta

NAMES = ["al", "ala", "bo", "cy", "dee", "deed", "eve", "flo", "gus", "hal", "ira", "jo", "kim", "lou", "moe", "zed"]
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    players = rng.sample(NAMES, rng.randint(12, 16) if large else rng.randint(6, 9))
    days = _days(rng, rng.randint(12, 20) if large else rng.randint(4, 8))
    if rng.random() < 0.02:
        days = days[:rng.randint(0, 1)]
    # how often each one takes part, and how often that ends in a disqualification
    habits = {name: (rng.choice([0.25, 0.6, 0.85, 1, 1]), rng.choice([0, 0, 0.1, 0.2, 0.55])) for name in players}
    twins = rng.sample(players, 2) if rng.random() < 0.4 else None  # two who finish side by side every time
    ties = rng.choice([0.1, 0.3, 0.5])
    events = [{"day": day.isoformat(), "results": _results(rng, habits, ties, twins)} for day in days]
    starts = [sum(any(r["player"] == name for r in event["results"]) for event in events) for name in players]
    rng.shuffle(events)
    return {
        "events": events,
        "points": _points(rng),
        "best": rng.randint(3, 8) if large else rng.choice([1, 2, 2, 3, 3, 4, 5]),
        "half_until": _cutoff(rng, days).isoformat(),
        "min_starts": rng.choice([0, 1, 2, rng.choice(starts), rng.choice(starts), rng.choice(starts)]),
    }


def _days(rng, count):
    """Days in order, some of them neighbours, often on both sides of a new year."""
    day = date(rng.randint(2001, 2097), rng.choice([1, 6, 10, 11, 12]), rng.randint(1, 28))
    days = []
    for _ in range(count):
        days.append(day)
        day += timedelta(days=rng.choice([1, 1, 2, 7, 13, 30]))
    return days


def _cutoff(rng, days):
    if not days:
        return date(2050, 6, 30)
    kind = rng.random()
    if kind < 0.55:
        return rng.choice(days[:-1] or days)
    if kind < 0.85:
        return days[0] - timedelta(days=rng.choice([1, 1, 20]))
    if kind < 0.93:
        return days[-1] + timedelta(days=rng.choice([0, 1, 20]))
    return min(max(rng.choice(days) + timedelta(days=rng.choice([-1, 1])), FIRST), LAST)


def _points(rng):
    kind = rng.random()
    if kind < 0.5:  # few different values, so that sums are often equal
        values = [rng.randint(1, 6) for _ in range(rng.randint(2, 8))]
    elif kind < 0.7:  # the first places earn the same
        top = rng.randint(2, 9)
        values = [top] * rng.randint(2, 3) + [rng.randint(0, top) for _ in range(rng.randint(0, 6))]
    elif kind < 0.9:
        values = [rng.randint(1, 30) for _ in range(rng.randint(3, 10))]
    elif kind < 0.97:
        values = [rng.randint(0, 1000) for _ in range(rng.randint(1, 30))]
    else:
        values = [rng.randint(0, 1)] * rng.randint(1, 4)
    return sorted(values, reverse=True)


def _results(rng, habits, ties, twins):
    starters = [name for name, (takes_part, _) in habits.items() if rng.random() < takes_part and not (twins and name == twins[1])]
    rng.shuffle(starters)
    results, place, taken = [], 1, 0
    for name in starters:
        together = twins if twins and name == twins[0] else [name]
        if rng.random() < habits[name][1]:
            results += [{"player": each, "place": None} for each in together]
            continue
        if taken and rng.random() >= ties:
            place = taken + 1
        taken += len(together)
        results += [{"player": each, "place": place} for each in together]
    rng.shuffle(results)
    return results
