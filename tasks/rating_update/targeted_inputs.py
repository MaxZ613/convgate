"""Inputs for rating_update: few players who meet often, in all roles: new, top by peak only, unrated, idle, far apart; sums that
end on a half; more games per pair than count; forfeits. Some clubs have one factor and no decay, where points are conserved."""

NAMES = ["anna", "ben", "bea", "carl", "dora", "emil", "fay", "gus", "hal", "ida", "x", "abcdefghijkl"]


def generate(rng):
    even = rng.random() < 0.25  # everybody has the same factor and nobody decays
    names = rng.sample(NAMES, rng.randint(3, 8))
    base, step = rng.choice([1000, 1500, 2000]), rng.choice([1, 5, 25, 25, 50])
    spread = rng.choice([100, 300, 700, 1000])
    top, new_until, floor = base + rng.choice([0, 50, 200, 400]), rng.choice([0, 5, 10, 30]), base + rng.choice([-1000, rng.randint(-300, 100)])
    players = []
    for name in names:
        rating = base + step * rng.randint(-spread // step, spread // step)
        peak = rating + rng.choice([0, 0, 3, 50, 400])
        if rng.random() < 0.3 and rating <= top:
            peak = top + rng.choice([0, 0, -1, 30])  # top by the peak alone, or just not
        games = max(0, new_until + rng.choice([-9, -3, -2, -1, 0, 1, 40]))
        if rng.random() < 0.15 and players and players[-1]["rating"] is not None:  # ties in the output
            rating, peak, games = (players[-1][key] for key in ("rating", "peak", "games"))
        player = {"name": name, "rating": rating, "peak": max(peak, rating), "games": games}
        if rng.random() < 0.25 and not even:
            player |= {"rating": None, "peak": None, "games": 0}
        players.append(player)
    if even:
        top, new_until = rng.choice([(4000, 0), (4000, 0), (0, new_until)])

    periods = []
    for _ in range(rng.choice([1, 2, 3, 4, 5, 6, 7])):
        active = rng.sample(names, rng.randint(2, len(names)))  # the others are idle
        pairs = [rng.sample(active, 2) for _ in range(rng.randint(1, 5))]
        games = []
        for _ in range(rng.choice([0, 1, 3, 5, 8, 12])):
            a, b = rng.sample(rng.choice(pairs), 2)
            forfeit = rng.random() < 0.2
            games.append({"a": a, "b": b, "winner": rng.choice([a, b] if forfeit else [a, a, b, None]), "forfeit": forfeit})
        periods.append(games)
    if rng.random() < 0.02:
        periods = []
    rng.shuffle(players)
    return {"players": players, "periods": periods, "min_games": rng.choice([1, 2, 2, 3, 3, 4, 6]),
            "pair_limit": rng.choice([1, 1, 2, 2, 3, 20]), "new_until": new_until, "top": top,
            "grace": rng.choice([0, 1, 1, 1, 2, 2, 3]), "decay": 0 if even else rng.choice([0, 7, 7, 20, 20, 60, 60, 200]), "floor": floor}
