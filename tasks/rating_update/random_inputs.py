"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at limits, halves or long breaks, on purpose. Don't tune it to catch more.
"""

NAMES = ["anna", "ben", "carla", "david", "emma", "felix", "greta", "hugo", "ida", "jonas"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    names = rng.sample(NAMES, rng.randint(2, 10))
    return {
        "players": [_player(rng, name) for name in names],
        "periods": [[_game(rng, names) for _ in range(rng.randint(0, 15))] for _ in range(rng.randint(1, 8))],
        "min_games": rng.randint(1, 8),
        "pair_limit": rng.randint(1, 5),
        "new_until": rng.randint(5, 40),
        "top": rng.randint(1800, 2400),
        "grace": rng.randint(0, 4),
        "decay": rng.randint(0, 50),
        "floor": rng.randint(800, 1500),
    }


def _player(rng, name):
    if rng.random() < 0.25:
        return {"name": name, "rating": None, "peak": None, "games": 0}
    rating = rng.randint(1000, 2400)
    return {"name": name, "rating": rating, "peak": rating + rng.randint(0, 200), "games": rng.randint(0, 100)}


def _game(rng, names):
    a, b = rng.sample(names, 2)
    forfeit = rng.random() < 0.05
    winner = rng.choice([a, b] if forfeit else [a, b, None])
    return {"a": a, "b": b, "winner": winner, "forfeit": forfeit}
