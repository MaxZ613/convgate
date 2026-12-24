"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import date, timedelta

NAMES = ["a", "ab", "b", "ba", "cleo", "dan", "eve", "finn", "gus", "zoe"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _level, _level, _disqualified, _extreme])(rng)


def _days(rng, n):
    """`n` different days close together, often across a change of year or a leap day."""
    first = rng.choice([date(2023, 12, 28), date(2024, 2, 26), date(2000, 1, 1), date(2099, 11, 1), date(2024, 9, 28)])
    return [(first + timedelta(days=day)).isoformat() for day in rng.sample(range(n + 3), n)]


def _results(rng, starters, ties, out):
    """Finishing places in a random order, tied with chance `ties` and disqualified with chance `out`."""
    results, place, taken = [], 1, 0
    for player in rng.sample(starters, len(starters)):
        if rng.random() < out:
            results.append({"player": player, "place": None})
            continue
        if rng.random() >= ties:
            place = taken + 1
        taken += 1
        results.append({"player": player, "place": place})
    rng.shuffle(results)
    return results


def _input(rng, days, results, points, best, min_starts):
    """`half_until` is often the day of an event, so that the day itself matters."""
    events = [{"day": day, "results": found} for day, found in zip(days, results)]
    half_until = rng.choice([*days, *days, "2000-01-01", "2024-01-01", "2099-12-31"])
    return {"events": events, "points": points, "best": best, "half_until": half_until, "min_starts": min_starts}


def _points(rng, high, n):
    return sorted((rng.randint(0, high) for _ in range(n)), reverse=True)


def _mixed(rng):
    """A few players and events, with small points, so that much is equal."""
    players = rng.sample(NAMES, rng.randint(1, 6))
    days = _days(rng, rng.randint(0, 7))
    results = [_results(rng, rng.sample(players, rng.randint(0, len(players))), 0.3, 0.12) for _ in days]
    points = rng.choice([[10, 6, 4, 3, 2, 1], [5, 3, 1], [3, 2, 1], [25, 18, 15, 12], _points(rng, 12, rng.randint(1, 6))])
    return _input(rng, days, results, points, rng.randint(1, 4), rng.randint(0, 4))


def _level(rng):
    """Few players who all start often, and points that let two places be worth as much as one better one."""
    players = rng.sample(NAMES, rng.randint(2, 4))
    days = _days(rng, rng.randint(3, 8))
    results = [_results(rng, players, 0.15, 0.05) for _ in days]
    points = rng.choice([[2, 1], [4, 2, 1], [2, 2, 1], [3, 2, 1], [1], [2, 1, 1, 0], [6, 3, 3, 1]])
    return _input(rng, days, results, points, rng.randint(1, 4), rng.randint(0, 3))


def _disqualified(rng):
    """Many disqualifications, sometimes more of them than results that count."""
    players = rng.sample(NAMES, rng.randint(1, 5))
    days = _days(rng, rng.randint(2, 7))
    results = [_results(rng, rng.sample(players, rng.randint(1, len(players))), 0.2, 0.45) for _ in days]
    return _input(rng, days, results, _points(rng, 20, rng.randint(2, 5)), rng.randint(1, 4), rng.randint(0, 5))


def _extreme(rng):
    """The biggest sizes the spec allows, or a season without events or results."""
    if rng.random() < 0.3:
        days = _days(rng, rng.randint(0, 2))
        return _input(rng, days, [[] for _ in days], [rng.randint(0, 9)], rng.randint(1, 30), rng.randint(0, 30))
    players = [a + b * 11 for a in "abcdef" for b in "vwxyz"]
    days = _days(rng, 30)
    results = [_results(rng, rng.sample(players, rng.randint(20, 30)), 0.2, 0.1) for _ in days]
    points = _points(rng, 1000, rng.randint(10, 30))
    return _input(rng, days, results, points, rng.choice([1, 10, 29, 30]), rng.choice([0, 25, 30]))
