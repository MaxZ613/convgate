"""Allowed inputs for rating_update, aimed at the limits and exceptions of spec.md. Every choice goes through `rng`."""

NAMES = ["anna", "ben", "carla", "david", "emma", "felix", "greta", "hugo", "ida", "jonas", "a", "ab", "aa", "z",
         "zoe", "benedict", "maximiliane", "otto"]
STEPS = [0, 0, 25, 25, 50, 75, 100, 175, 225, 325, 375, 399, 400, 401, 425, 500, 700, 950]


def generate(rng):
    """One input. `rng` is a random.Random."""
    size = rng.random()
    count = rng.randint(2, 4) if size < 0.15 else rng.randint(5, 9) if size < 0.95 else rng.randint(12, 24)
    names = rng.sample(NAMES, min(count, len(NAMES)))
    names += ["p" + chr(97 + i) for i in range(count - len(names))]
    base = rng.choice([0, 100, 300, 1000, 1500, 1500, 1800, 2000, 2600])
    players = [_player(rng, name, base) for name in names]
    if all(player["rating"] is None for player in players):
        players[0] = {"name": names[0], "rating": base, "peak": base + 100, "games": 10}
    _ties(rng, players)
    rated = [player for player in players if player["rating"] is not None]
    lagging = [player for player in rated if player["peak"] > player["rating"]] or rated
    someone = rng.choice(lagging)
    top = rng.choice([someone["peak"], someone["peak"], someone["peak"] + 1, rng.choice(rated)["peak"] + 10, base + 600])
    grace = rng.choice([0, 0, 1, 1, 2, 3])
    periods = 1 if rng.random() < 0.4 else rng.randint(2, 5 + grace)
    pair_limit = rng.choice([1, 1, 2, 2, 3, 4])
    return {
        "players": players,
        "periods": _periods(rng, players, periods, pair_limit),
        "min_games": rng.choice([1, 2, 2, 3, 3, 4, 5, 6]),
        "pair_limit": pair_limit,
        "new_until": min(100, max(0, rng.choice(rated)["games"] + rng.choice([0, 1, 1, 2, 4]))),
        "top": _inside(top),
        "grace": grace,
        "decay": rng.choice([0, 1, 7, 10, 25, 40, 60, 200]),
        "floor": _inside(rng.choice(rated)["rating"] - rng.choice([-50, 0, 5, 15, 30, 90, 300, 1000])),
    }


def _inside(rating):
    return min(4000, max(0, rating))


def _player(rng, name, base):
    if rng.random() < 0.27:
        return {"name": name, "rating": None, "peak": None, "games": 0}
    rating = _inside(base + rng.choice(STEPS) + (rng.randint(-12, 12) if rng.random() < 0.3 else 0))
    peak = _inside(rating + rng.choice([0, 0, 1, 5, 30, 100, 250]))
    games = rng.choice([0, 3, 8, 19, 20, 28, 29, 30, 31, 60, 250])
    return {"name": name, "rating": rating, "peak": peak, "games": games}


def _ties(rng, players):
    """Gives some players the rating, and at times the number of games, of another one."""
    rated = [player for player in players if player["rating"] is not None]
    for player in rated[1:]:
        if rng.random() < 0.25:
            other = rng.choice(rated)
            player["rating"], player["peak"] = other["rating"], max(player["peak"], other["rating"])
            if rng.random() < 0.5:
                player["games"] = other["games"]


def _periods(rng, players, count, pair_limit):
    names = [player["name"] for player in players]
    unrated = {player["name"] for player in players if player["rating"] is None}
    absent = rng.sample(names, rng.randint(0, max(0, len(names) - 3)))  # these play in few periods
    favourites = [rng.sample(names, 2) for _ in range(2)]
    periods = []
    for number in range(count):
        here = [name for name in names if rng.random() < (0.2 if name in absent else 0.8)]
        if len(here) < 2:
            here = rng.sample(names, 2)
        games = []
        if rng.random() < 0.93:
            for _ in range(rng.randint(2, 4 + len(here))):
                pair = rng.choice(favourites) if rng.random() < 0.25 else rng.sample(here, 2)
                if set(pair) <= unrated and rng.random() < 0.6:
                    pair = rng.sample(here, 2)
                repeats = rng.randint(1, pair_limit + 1) if rng.random() < 0.35 else 1
                games += [_game(rng, *pair) for _ in range(repeats)]
            if rng.random() < 0.6:
                games.insert(rng.randint(0, len(games)), _forfeit(rng, *rng.sample(names, 2)))
        periods.append(games[:100])
    return periods


def _game(rng, a, b):
    if rng.random() < 0.5:
        a, b = b, a
    if rng.random() < 0.08:
        return _forfeit(rng, a, b)
    return {"a": a, "b": b, "winner": rng.choice([a, b, a, b, None]), "forfeit": False}


def _forfeit(rng, a, b):
    return {"a": a, "b": b, "winner": rng.choice([a, b]), "forfeit": True}
