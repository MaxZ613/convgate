"""Inputs aimed at the rules of spec.md: ties, equal results, the cut-off day, disqualifications, equal season points."""
from datetime import date, timedelta

NAMES = ["a", "al", "alma", "anna", "ann", "ben", "bo", "carla", "david", "emma", "felix", "greta", "hugo", "ida", "jonas",
         "karin", "leo", "mia", "nils", "olga", "paul", "rosa", "sven", "tom", "ulla", "vera", "will", "xaver", "yara", "zoe"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    size = rng.random()
    if size < 0.02:
        players, count = rng.sample(NAMES, rng.randint(1, 3)), rng.randint(0, 2)
    elif size < 0.06:
        players, count = rng.sample(NAMES, rng.randint(18, 30)), rng.randint(16, 28)
    else:
        players, count = rng.sample(NAMES, rng.randint(6, 12)), rng.randint(5, 10)

    first = date(rng.randint(2001, 2097), rng.randint(1, 12), rng.randint(1, 28))
    days = sorted(rng.sample(range(rng.choice([15, 60, 400])), count)) if count <= 15 else rng.sample(range(400), count)
    days = [(first + timedelta(days=day)).isoformat() for day in sorted(days)]

    tie, out, absent = rng.choice([0.15, 0.35, 0.55]), rng.choice([0.05, 0.12, 0.2]), rng.choice([0.1, 0.25, 0.4])
    often_out = rng.choice(players)
    events = [{"day": day, "results": _results(rng, players, tie, out, absent, often_out)} for day in days]
    if events and rng.random() < 0.05:
        rng.choice(events)["results"] = []

    starts = sorted(sum(r["player"] == p for e in events for r in e["results"]) for p in players)
    middle = starts[rng.randint(0, len(starts) // 2)]
    rng.shuffle(events)
    return {
        "events": events,
        "points": _points(rng, len(players)),
        "best": max(1, min(30, rng.randint(1, max(1, count * 2 // 3)))),
        "half_until": _cut_off(rng, days, first),
        "min_starts": max(0, min(30, middle + rng.choice([0, 0, 0, 1]))),
    }


def _results(rng, players, tie, out, absent, often_out):
    results, place, taken = [], 1, 0
    for player in rng.sample(players, len(players)):
        if rng.random() < absent:
            continue
        if rng.random() < (0.6 if player == often_out else out):
            results.append({"player": player, "place": None})
            continue
        if taken and rng.random() >= tie:
            place = taken + 1
        taken += 1
        results.append({"player": player, "place": place})
    rng.shuffle(results)
    return results


def _points(rng, players):
    length = min(30, rng.choice([rng.randint(1, players), players, players + rng.randint(0, 3)]))
    style = rng.random()
    if style < 0.2:
        return [rng.randint(1, 9)] * length
    if style < 0.6:  # the first places earn the same
        top = rng.randint(2, 4)
        values = [0] * length
        value = rng.randint(1, 2)
        for i in range(length - 1, -1, -1):
            values[i] = value
            if i >= top:
                value += rng.choice([0, 1, 1, 2])
        return values
    if style < 0.85:
        return sorted((rng.randint(0, 12) for _ in range(length)), reverse=True)
    return sorted((rng.randint(0, rng.choice([100, 1000])) for _ in range(length)), reverse=True)


def _cut_off(rng, days, first):
    choice = rng.random()
    if not days or choice < 0.3:
        return (first - timedelta(days=rng.randint(1, 40))).isoformat()
    if choice < 0.85:
        return rng.choice(days)
    return (date.fromisoformat(rng.choice(days)) + timedelta(days=rng.choice([-1, 1]))).isoformat()
