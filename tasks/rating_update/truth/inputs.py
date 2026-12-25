"""Truth inputs: mostly few players and settings close to their limits. No grader sees them."""

NAMES = ["a", "ab", "b", "ba", "c", "d", "e", "zz"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _steps, _steps, _first, _first, _breaks, _breaks, _pairs, _large])(rng)


def _player(rng, name, rating, games=None, peak=None):
    if rating is None:
        return {"name": name, "rating": None, "peak": None, "games": 0}
    rating = min(4000, max(0, rating))
    peak = rating + rng.choice([0, 0, 5, 100]) if peak is None else peak
    return {"name": name, "rating": rating, "peak": min(4000, max(rating, peak)),
            "games": rng.randint(0, 12) if games is None else games}


def _game(rng, a, b, forfeit=0.08):
    if rng.random() < 0.5:
        a, b = b, a
    if rng.random() < forfeit:
        return {"a": a, "b": b, "winner": rng.choice([a, b]), "forfeit": True}
    return {"a": a, "b": b, "winner": rng.choice([a, b, None]), "forfeit": False}


def _games(rng, names, count, **options):
    return [_game(rng, *rng.sample(names, 2), **options) for _ in range(count)]


def _input(rng, players, periods, **settings):
    rng.shuffle(players)
    return {
        "players": players, "periods": periods, "min_games": rng.randint(1, 4), "pair_limit": rng.randint(1, 3),
        "new_until": rng.randint(0, 12), "top": 2000, "grace": rng.randint(0, 2), "decay": rng.choice([0, 10, 25, 60]),
        "floor": rng.choice([1000, 1480, 1500]),
    } | settings


def _mixed(rng):
    """A bit of everything, with ratings on both sides of `top` and around the widest difference."""
    names = rng.sample(NAMES, rng.randint(2, 6))
    middle = rng.choice([1500, 1700, 1990])
    players = [_player(rng, name, None if rng.random() < 0.25 else middle + rng.choice([-401, -200, -25, 0, 0, 25, 199, 401]))
               for name in names]
    return _input(rng, players, [_games(rng, names, rng.randint(0, 7)) for _ in range(rng.randint(0, 5))])


def _steps(rng):
    """Players about to stop being new or to become a top player, and sums that end on a half."""
    names = rng.sample(NAMES, rng.randint(2, 4))
    new_until = rng.randint(1, 10)
    players = [_player(rng, name, 1950 + 25 * rng.randint(-6, 4), max(0, new_until + rng.choice([-2, -1, 0, 1])),
                       rng.choice([None, 1999, 2000, 2001])) for name in names]
    return _input(rng, players, [_games(rng, names, rng.randint(1, 5)) for _ in range(rng.randint(1, 4))],
                  new_until=new_until, pair_limit=rng.randint(2, 5))


def _first(rng):
    """Mostly players without a rating, who get one along the way and then play each other."""
    names = rng.sample(NAMES, rng.randint(3, 6))
    rated = rng.randint(1, 2)
    players = [_player(rng, name, rng.choice([100, 300, 1500, 1501, 2100]) if i < rated else None)
               for i, name in enumerate(names)]
    return _input(rng, players, [_games(rng, names, rng.randint(2, 8)) for _ in range(rng.randint(1, 6))],
                  min_games=rng.randint(1, 6), floor=rng.choice([0, 100, 1480]))


def _breaks(rng):
    """Long rows of periods in which most players do nothing, or only turn up for a forfeited or unrated game."""
    names = rng.sample(NAMES, rng.randint(2, 5))
    floor = rng.choice([1000, 1400, 1480])
    players = [_player(rng, name, floor + rng.choice([-20, 0, 1, 30, 100, 400]) if rng.random() < 0.8 else None)
               for name in names]
    periods = [_games(rng, names, rng.choice([0, 0, 0, 1, 1, 2]), forfeit=0.4) for _ in range(rng.randint(2, 9))]
    return _input(rng, players, periods, floor=floor, grace=rng.randint(0, 4), pair_limit=1)


def _pairs(rng):
    """Two players who meet again and again, with forfeits between."""
    names = rng.sample(NAMES, 3)
    players = [_player(rng, name, rng.choice([None, 1500, 1600, 1610, 1900])) for name in names]
    periods = [_games(rng, names[:2], rng.randint(1, 6), forfeit=0.25) + _games(rng, names, 1) for _ in range(rng.randint(1, 3))]
    return _input(rng, players, periods, pair_limit=rng.randint(1, 4))


def _large(rng):
    """Big sizes and the ends of the ranges."""
    names = [a + b for a in "abcdefgh" for b in "abcde"][: rng.choice([2, 10, 40])]
    players = [_player(rng, name, rng.choice([None, 0, 1, 4000, rng.randint(0, 4000)]), rng.choice([0, 100, 10_000]))
               for name in names]
    big = rng.random() < 0.15
    periods = [_games(rng, names, rng.randint(50, 100) if big else rng.randint(0, 9)) for _ in range(24 if big else 3)]
    return _input(rng, players, periods, min_games=rng.choice([1, 20]), pair_limit=rng.choice([1, 20]),
                  new_until=rng.choice([0, 100]), top=rng.choice([0, 4000]), grace=rng.choice([0, 24]),
                  decay=rng.choice([0, 200]), floor=rng.choice([0, 4000]))
