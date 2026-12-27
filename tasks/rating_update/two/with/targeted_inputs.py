"""Targeted inputs for rating_update. Every choice is made through `rng`."""

NAMES = ["a", "ab", "b", "ba", "carla", "david", "emma", "felix", "greta", "hugo", "ida", "jonas", "lena", "z"]
OFFSETS = [0, 0, 1, 2, 3, 25, 50, 75, 125, 175, 210, 333, 399, 400, 401, 430, 500, 700, 950]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    names = rng.sample(NAMES, rng.randint(10, 14) if large else rng.choice([2, 3, 4, 5, 6, 6, 7, 8]))
    center = rng.choice([0, 150, 1200, 1500, 1500, 1625, 2000, 2700])
    settings = {
        "min_games": rng.choice([1, 2, 2, 3, 3, 4, 5, 6]),
        "pair_limit": rng.choice([1, 2, 2, 3, 3, 4, 5, 7]),
        "new_until": rng.choice([0, 3, 8, 15, 30, 30]),
        "top": center + rng.choice([100, 300, 450, 700, 1000]),
        "grace": rng.choice([0, 1, 1, 2, 2, 3]),
        "decay": rng.choice([0, 1, 7, 10, 25, 40, 90]),
        "floor": 0,
    }
    players = [_player(rng, name, center, settings) for name in names]
    if all(player["rating"] is None for player in players):
        players[0] = _rated(rng, names[0], center, settings)
    rated = [player["rating"] for player in players if player["rating"] is not None]
    settings["floor"] = _within(rng.choice(rated) + rng.choice([-300, -60, -30, -15, -5, -1, 0, 20, -200]))
    count = rng.randint(9, 24) if large else rng.choice([1, 1, 1, 2, 2, 3, 3, 4, 5, 6, 7])
    if rng.random() < 0.01:
        count = 0
    habits = {name: _habit(rng, count) for name in names}
    periods = [_period(rng, [name for name in names if habits[name][i]], names, settings) for i in range(count)]
    return {"players": players, "periods": periods, **settings}


def _within(value):
    return max(0, min(4000, value))


def _player(rng, name, center, settings):
    if rng.random() < 0.27:
        return {"name": name, "rating": None, "peak": None, "games": 0}
    return _rated(rng, name, center, settings)


def _rated(rng, name, center, settings):
    rating = _within(center + rng.choice(OFFSETS))
    top, new = settings["top"], settings["new_until"]
    peak = max(rating, _within(rng.choice([rating, rating, rating + 4, top - 1, top - 3, top, top, top + 60])))
    games = max(0, new + rng.choice([-20, -6, -3, -2, -1, -1, 0, 0, 1, 40, 200]))
    return {"name": name, "rating": rating, "peak": peak, "games": games}


def _habit(rng, count):
    """In which periods a player plays."""
    kind = rng.random()
    if kind < 0.35:
        return [True] * count
    if kind < 0.65:
        last = rng.randint(0, count)
        return [i < last for i in range(count)]
    if kind < 0.75:
        first = rng.randint(0, count)
        return [i >= first for i in range(count)]
    return [rng.random() < 0.5 for _ in range(count)]


def _period(rng, active, names, settings):
    games = []
    if len(active) >= 2:
        for _ in range(rng.randint(1, max(1, len(active) - 1))):
            a, b = rng.sample(active, 2)
            limit = settings["pair_limit"]
            number = rng.choice([1, 1, 2, limit, limit, limit + 1, limit + 2])
            same = rng.random() < 0.4
            winner = rng.choice([a, b, None])
            for _ in range(number):
                pair = [a, b] if rng.random() < 0.5 else [b, a]
                games.append({"a": pair[0], "b": pair[1], "winner": winner if same else rng.choice([a, b, None]),
                              "forfeit": False})
    if rng.random() < 0.6:
        rng.shuffle(games)
    for _ in range(rng.choice([0, 0, 1, 1, 2])):
        a, b = rng.sample(names, 2)
        games.insert(rng.randint(0, len(games)), {"a": a, "b": b, "winner": rng.choice([a, b]), "forfeit": True})
    return games[:100]
