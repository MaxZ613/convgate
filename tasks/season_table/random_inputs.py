"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at equal points, the cut-off day or many disqualifications, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta

NAMES = ["anna", "ben", "carla", "david", "emma", "felix", "greta", "hugo", "ida", "jonas", "karin", "leo"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    first = date(2024, 1, 1) + timedelta(days=rng.randint(0, 100))
    days = rng.sample(range(200), rng.randint(1, 10))
    players = rng.sample(NAMES, rng.randint(2, len(NAMES)))
    return {
        "events": [{"day": (first + timedelta(days=day)).isoformat(), "results": _results(rng, players)} for day in days],
        "points": sorted((rng.randint(0, 100) for _ in range(rng.randint(3, 10))), reverse=True),
        "best": rng.randint(1, 8),
        "half_until": (first + timedelta(days=rng.randint(0, 200))).isoformat(),
        "min_starts": rng.randint(0, 5),
    }


def _results(rng, players):
    starters = rng.sample(players, rng.randint(1, len(players)))
    results, place, taken = [], 1, 0
    for player in starters:
        if rng.random() < 0.08:
            results.append({"player": player, "place": None})
            continue
        if taken and rng.random() > 0.15:  # otherwise tied with the player before
            place = taken + 1
        taken += 1
        results.append({"player": player, "place": place})
    rng.shuffle(results)
    return results
