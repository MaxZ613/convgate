"""Short seasons of few players with small point tables, so that equal results and equal seasons are common, with ties, shared
first places, disqualifications, places beyond the table, a cut-off on an event's day, and starts near min_starts."""
from datetime import date, timedelta


def generate(rng):
    names = ["zoe", "ann", "bo", "cy", "abe", "anna", "max", "eve"][:rng.choice([3, 4, 5, 6, 8])]
    table = rng.choice([[3, 2, 1], [5, 3, 1], [10, 6, 4], [10, 8, 6, 1], [7, 7, 3], [4, 3, 3, 2, 1], [4, 3, 3], [2, 1], [25, 18, 15, 12],
                        [5, 5, 5], [9, 5], [6, 5, 4, 3], [3, 1, 0, 0], [1000, 999, 3], [1]])
    count = rng.choice([3, 4, 5, 6, 7, 8, 10])
    first = date(rng.randrange(2000, 2099), rng.choice([2, 6, 11, 12]), rng.randrange(1, 29))
    days = [(first + timedelta(days=n)).isoformat() for n in sorted(rng.sample(range(40), count))]
    turnout, ties = rng.choice([0.6, 0.8, 1]), rng.choice([0.1, 0.3, 0.5])
    out = rng.choice([0, 0.12, 0.12, 0.3])
    events = []
    for day in days:
        there = [name for name in names if rng.random() < turnout]
        rng.shuffle(there)
        results, place, at = [], 1, 0
        for name in there:
            if rng.random() < out:
                results.append({"player": name, "place": None})
                continue
            at += 1
            if at == 1 or rng.random() >= ties:
                place = at
            results.append({"player": name, "place": place})
        rng.shuffle(results)
        events.append({"day": day, "results": results})
    if rng.random() < 0.35 and count >= 4:
        # Two players with mirrored results: the same points, but perhaps on other days
        for a, b in zip(events[::2], events[1::2]):
            swap = {names[0]: names[1], names[1]: names[0]}
            b["results"] = [{**r, "player": swap.get(r["player"], r["player"])} for r in a["results"]]
    half = rng.choice([*days[:-1], days[count // 2], days[0]])
    if rng.random() < 0.25:
        half = (date.fromisoformat(half) + timedelta(days=rng.choice([-1, 1]))).isoformat()
        half = max(half, "2000-01-01")
    rng.shuffle(events)
    usual = max(1, round(count * turnout))
    return {"events": events, "points": table, "best": rng.choice([1, 1, 2, 2, 3, 4, max(1, usual - 1)]), "half_until": half,
            "min_starts": rng.choice([0, 1, usual - 1, usual, usual, usual + 1])}
