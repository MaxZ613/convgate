"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- diff-400: a rated game between ratings exactly 400 apart
- diff-over: one between ratings 401 or more apart
- half-up: a change of a whole number and a half, upwards
- half-down: the same downwards
- top-equal: a player with a rated game whose peak is exactly `top`
- top-below: one whose peak is one below `top`
- top-faded: a top player whose rating is below `top`
- top-new: a top player with fewer than `new_until` games
- top-reached: a player who becomes a top player and plays rated games later
- new-last: a player with one game fewer than `new_until`
- new-equal: a player with exactly `new_until` games
- pair-equal: exactly `pair_limit` games between two players in a period
- pair-over: more than that
- pair-forfeit: a forfeited game before the last rated ones of a pair that is over the limit
- pair-again: the same two players over the limit in one period, and playing again in the next
- both-unrated: a game between two players without a rating
- against-unrated: a player with a rating plays one without
- first-equal: a player gets a rating with exactly `min_games` games
- first-more: a player gets a rating with more than that
- first-periods: a player gets a rating from games of several periods
- first-floor: the average worth is not a whole number
- first-negative: the average worth is negative and not a whole number
- first-used: a player who got a rating plays rated games later
- first-missing: a player stays one game short of a rating
- away-grace: a player with a rating is away for exactly `grace` periods in a row, and then plays
- away-one-more: one period longer
- away-forfeit: the only game of a player with a rating in a period is one that player forfeited
- stay-forfeit: the only game of a player with a rating in a period is one won by forfeit
- decay-to-floor: a loss that would go below `floor`
- decay-below: a player away for too long whose rating is already at or below `floor`
- peak-raised: a peak that is raised
- tie-games: equal ratings at the end, separated by `games`
- tie-name: equal ratings and `games` at the end
- no-periods: `periods` is empty
- empty-period: a period without games
- large: 12 or more periods
"""

NAMES = ["b", "ab", "a", "zoe", "ba", "maximilianus", "c", "abc", "yan", "d"]
STEPS = [0, 0, 1, 25, 50, 75, 125, 150, 399, 400, 400, 401, 425, 450, 800]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    base, top = rng.choice([(1500, 1900), (1500, 1650), (1200, 1500), (200, 600), (30, 300), (30, 300), (3100, 3500)])
    new_until = rng.choice([0, 10, 30])
    names = rng.sample(NAMES, rng.randint(2, 7))
    unrated = rng.choice([0, 0.2, 0.5])
    players = [_player(rng, name, base, top, new_until, unrated) for name in names]
    rated = [player for player in players if player["rating"] is not None]
    if len(rated) > 1 and rng.random() < 0.4:  # two players alike in everything but their names
        rated[1].update(rated[0], name=rated[1]["name"])
    large = rng.random() < 0.06
    count = rng.randint(12, 24) if large else 0 if rng.random() < 0.05 else rng.randint(1, 6)
    pair_limit = rng.choice([1, 2, 2, 3])
    newcomers = [player["name"] for player in players if player["rating"] is None]
    newcomer = rng.choice(newcomers) if newcomers else None
    weak = newcomer if rng.random() < 0.5 else None  # loses every game that is played
    away = rng.sample(names, len(names) // 3)  # they rarely play
    return {
        "players": players,
        "periods": [_period(rng, names, away, newcomer, weak, pair_limit) for _ in range(count)],
        "min_games": rng.choice([1, 2, 3, 4]),
        "pair_limit": pair_limit,
        "new_until": new_until,
        "top": top,
        "grace": rng.choice([0, 1, 1, 2, 3]),
        "decay": rng.choice([0, 7, 25, 25, 200]),
        "floor": base + rng.choice([-10, 0, 0, 20, 200]) if rng.random() < 0.8 else 0,
    }


def _player(rng, name, base, top, new_until, unrated):
    if rng.random() < unrated:
        return {"name": name, "rating": None, "peak": None, "games": 0}
    rating = min(base + rng.choice(STEPS), 4000)
    peak = max(rating, rng.choice([rating, rating, rating + 5, top - 1, top, top + 1]))
    games = max(0, new_until + rng.choice([-1, 0, 0, -3, 50]))
    return {"name": name, "rating": rating, "peak": min(peak, 4000), "games": games}


def _period(rng, names, away, newcomer, weak, pair_limit):
    if rng.random() < 0.12:
        return []
    active = [name for name in names if name not in away or rng.random() < 0.25]
    if len(active) < 2:
        active = names
    games = []
    for _ in range(rng.randint(1, 4)):
        pair = rng.sample(active, 2)
        # Mostly single games; otherwise a series that ends at the limit for a pair or goes past it.
        length = 1 if rng.random() < 0.5 else pair_limit + rng.choice([0, 1, 2])
        games += [_game(rng, weak, *rng.sample(pair, 2)) for _ in range(length)]
    if newcomer and rng.random() < 0.5:  # somebody without a rating meets several players
        others = [name for name in names if name != newcomer]
        games += [_game(rng, weak, newcomer, other) for other in rng.sample(others, min(3, len(others)))]
    if rng.random() < 0.3:
        rng.shuffle(games)
    if rng.random() < 0.35:
        games.append(_forfeit(rng, *rng.sample(names, 2)))
    return games


def _game(rng, weak, a, b):
    if rng.random() < 0.08:
        return _forfeit(rng, a, b)
    winner = rng.choice([a, b, None]) if weak not in (a, b) else a if b == weak else b
    return {"a": a, "b": b, "winner": winner, "forfeit": False}


def _forfeit(rng, a, b):
    return {"a": a, "b": b, "winner": rng.choice([a, b]), "forfeit": True}
