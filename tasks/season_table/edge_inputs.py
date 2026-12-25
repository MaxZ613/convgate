"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- cut-off: an event on `half_until`, one the day before, one the day after
- half-odd: an odd number of points in the early season, so that half of it is rounded up
- half-drops: an early result that earned more before halving is dropped for a later one
- share-rest: tied players share points that don't divide evenly
- share-rest-half: the same in the early season, so that both roundings apply
- share-past-end: a tied group takes places inside and beyond the end of `points`
- past-end: the first place beyond the end of `points`
- best-equal: exactly `best` results
- best-one-more: `best` + 1 results
- disq-fills: exactly `best` disqualifications, and other results
- disq-over: more than `best` disqualifications
- disq-room: a disqualification leaves room for some of the other results, not all
- drop-tie: the last result that counts has as many points as the first one dropped
- starts-equal: exactly `min_starts` starts
- starts-below: one start fewer than `min_starts`
- starts-zero: `min_starts` is 0
- starts-extra: a player reaches `min_starts` only with dropped results or disqualifications
- by-firsts: equal season points, separated by first places
- firsts-shared: a shared first place among the results that count of players with equal season points
- firsts-dropped: a dropped first place of a player with as many season points as another
- by-total: still equal, separated by the points of all results
- shared-rank: players share a rank and somebody is ranked after them
- unranked-order: several players are not ranked
- no-events: `events` is empty
- no-results: an event without results
- all-disq: an event in which everybody is disqualified
- one-point-entry: `points` has a single entry
- large: 20 or more events
"""
from datetime import date, timedelta

NAMES = ["ab", "b", "a", "ba", "zoe", "abc", "maximilianus", "c"]
POINTS = [
    [1], [5], [3, 2, 1], [5, 5, 3, 1], [7, 4, 4, 1], [10, 7, 5, 3, 1, 0], [9, 9, 9], [8, 3, 2, 2, 1],
    [0, 0], [1000, 999, 1],
]
CUTS = [date(2024, 2, 29), date(2023, 12, 31), date(2025, 2, 28), date(2024, 6, 30)]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    cut = rng.choice(CUTS)
    points = rng.choice(POINTS) if rng.random() < 0.8 else _falling(rng)
    if rng.random() < 0.03:
        return _input([], points, 1, cut, rng.randint(0, 1))
    large = rng.random() < 0.05
    count = rng.randint(20, 30) if large else rng.randint(2, 7)
    names = [a + b for a in "abcde" for b in "vwxyz"] if large else rng.sample(NAMES, rng.randint(2, 6))
    near = [offset for offset in (-1, 0, 1) if rng.random() < 0.6]
    far = [offset for offset in range(-40, 41) if abs(offset) > 1]
    offsets = near + rng.sample(far, max(0, count - len(near)))
    rng.shuffle(offsets)
    disqualified = rng.choice([0, 0.1, 0.4])
    events = []
    for offset in offsets:
        if events and rng.random() < 0.45:  # the event before once more, with two players swapped: equal seasons
            results = _swapped(events[-1]["results"], *rng.sample(names, 2))
        else:
            results = _results(rng, names, disqualified)
        rng.shuffle(results)
        events.append({"day": str(cut + timedelta(offset)), "results": results})
    best = rng.choice([1, 2, 2, 3, count - 1, count])
    return _input(events, points, best, cut, rng.choice([0, 1, 2, count - 1, count]))


def _input(events, points, best, cut, min_starts):
    return {"events": events, "points": list(points), "best": best, "half_until": str(cut), "min_starts": min_starts}


def _falling(rng):
    return sorted((rng.randint(0, 12) for _ in range(rng.randint(2, 6))), reverse=True)


def _results(rng, names, disqualified):
    kind = rng.random()
    if kind < 0.04:
        return []
    starters = [name for name in names if rng.random() < 0.85]
    rng.shuffle(starters)
    if kind < 0.08:
        return [{"player": name, "place": None} for name in starters]
    results, place, taken = [], 1, 0
    for name in starters:
        if rng.random() < disqualified:
            results.append({"player": name, "place": None})
            continue
        taken += 1
        if rng.random() < 0.65:  # otherwise tied with the player before
            place = taken
        results.append({"player": name, "place": place})
    return results


def _swapped(results, one, other):
    names = {one: other, other: one}
    return [{"player": names.get(result["player"], result["player"]), "place": result["place"]} for result in results]
