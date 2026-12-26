"""Inputs aimed at the rules of spec.md: limits, halves, breaks, first ratings and ties."""

NAMES = ["a", "aa", "ab", "abe", "b", "ben", "bo", "cy", "dora", "ed", "eda", "finn", "gus", "hal", "ida", "jo", "kim",
         "lee", "max", "ned", "oz", "pam", "quin", "ray", "sue", "ted", "uma", "vic", "wes", "xi", "yan", "z", "zoe",
         "zz", "maximilianab", "maximilianaa", "tom", "tomas", "una", "wim"]
GAPS = [0, 0, 5, 10, 25, 25, 50, 75, 125, 399, 400, 401, 450, 700]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    names = rng.sample(NAMES, rng.randint(12, 40) if large else rng.choice([1, 2, *[3, 4, 5, 6, 7] * 5]))
    base = rng.choice([rng.randint(1000, 2400), rng.randint(1000, 2400), rng.randint(0, 150), rng.randint(3600, 4000)])
    grace = rng.choice([0, 1, 1, 2, 2, 3])
    data = {
        "players": [],
        "periods": [],
        "min_games": rng.choice([1, 2, 2, 3, 3, 4, 5]),
        "pair_limit": rng.choice([1, 1, 2, 2, 3, 4]),
        "new_until": rng.choice([0, 1, 5, 10, 30, 30, 100]),
        "top": _inside(base + rng.choice([-100, 0, 10, 50, 200, 500])),
        "grace": grace,
        "decay": rng.choice([0, 1, 7, 15, 40, 200]),
        "floor": _inside(base + rng.choice([-600, -100, -20, -5, 0, 100])),
    }
    data["players"] = [_player(rng, name, base, data) for name in names]
    if all(player["rating"] is None for player in data["players"]):
        data["players"][0] |= {"rating": base, "peak": base, "games": data["new_until"]}
    _ties(rng, data["players"])

    count = rng.choice([1, 2, 3, 3, 4, 5, 6, grace + 4] * 3 + [0])
    resting = set(rng.sample(names, rng.randint(0, max(0, len(names) - 2))))
    for _ in range(count):
        if rng.random() < 0.15:
            data["periods"].append([])
            continue
        active = [name for name in names if name not in resting or rng.random() < 0.2]
        most = 60 if large else 9
        data["periods"].append(_games(rng, active, names, data["pair_limit"], rng.randint(1, most)))
    return data


def _inside(value):
    return max(0, min(4000, value))


def _player(rng, name, base, data):
    if rng.random() < 0.3:
        return {"name": name, "rating": None, "peak": None, "games": 0}
    near = rng.choice([base, base, data["floor"], data["top"]])
    rating = _inside(near + rng.choice([-1, 1]) * rng.choice([*GAPS, rng.randint(0, 600)]))
    peak = rng.choice([rating, rating, rating + rng.randint(1, 60), data["top"], data["top"] - 1])
    games = rng.choice([0, data["new_until"], data["new_until"] - 1, data["new_until"] - 2, data["new_until"] + 1,
                        rng.randint(0, 200)])
    return {"name": name, "rating": rating, "peak": _inside(max(rating, peak)), "games": max(0, games)}


def _ties(rng, players):
    """Gives some players the rating of another one, and sometimes the number of games too."""
    rated = [player for player in players if player["rating"] is not None]
    if len(rated) < 2 or rng.random() < 0.5:
        return
    first, second = rng.sample(rated, 2)
    second["rating"], second["peak"] = first["rating"], first["peak"]
    if rng.random() < 0.6:
        second["games"] = first["games"]


def _games(rng, active, names, limit, count):
    games = []
    if len(active) >= 2:
        for _ in range(count):
            games.append(_game(rng, *rng.sample(active, 2)))
        if rng.random() < 0.6:
            pair = rng.sample(active, 2)
            for _ in range(limit + rng.randint(0, 2)):
                rng.shuffle(pair)
                games.insert(rng.randint(0, len(games)), _game(rng, *pair))
    if len(names) >= 2 and rng.random() < 0.35:
        winner, loser = rng.sample(names, 2)
        games.insert(rng.randint(0, len(games)), {"a": loser, "b": winner, "winner": winner, "forfeit": True})
    return games


def _game(rng, a, b):
    forfeit = rng.random() < 0.08
    return {"a": a, "b": b, "winner": rng.choice([a, b] if forfeit else [a, a, b, b, None]), "forfeit": forfeit}
