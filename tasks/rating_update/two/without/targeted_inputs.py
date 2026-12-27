"""Targeted inputs for the rating update."""

NAMES = ["a", "aa", "ab", "ann", "anna", "b", "ben", "bo", "carla", "dan", "dana", "eve", "felix", "gil", "hugo", "ida",
         "jo", "jon", "jonas", "kim", "lena", "mo", "nina", "ole", "pia", "quinn", "rosa", "sam", "tom", "zed"]


def generate(rng):
    large = rng.random() < 0.05
    single = not large and rng.random() < 0.35
    base = rng.choice([0, 0, 100, 300, 1200, 1500, 1500, 1800, 2000, 3200])
    settings = {
        "min_games": rng.choice([1, 2, 3, 3, 3, 4, 5]),
        "pair_limit": rng.choice([1, 1, 2, 2, 3]),
        "new_until": rng.choice([0, 5, 10, 20, 30]),
        "top": base + 25 * rng.randint(8, 24),
        "grace": rng.choice([0, 1, 1, 2, 2, 3]),
        "decay": rng.choice([0, 7, 10, 25, 30, 30, 45, 45, 60, 60, 120, 200]),
        "floor": base + 25 * rng.randint(0, 16) + rng.choice([0, 0, 3]),
    }
    count = rng.randint(12, 20) if large else rng.randint(4, 8)
    names = rng.sample(NAMES, count + 3)
    unrated = 1 + (rng.random() < 0.6) + (large and 2) if rng.random() < 0.85 else 0
    players = [{"name": name, "rating": None, "peak": None, "games": 0} for name in names[:unrated]]
    players += [_rated(rng, name, base, settings) for name in names[unrated:count]]
    active = names[:count]
    if rng.random() < 0.75:
        # players who never play, with equal ratings
        twin = _rated(rng, names[count], base, settings)
        for name, more in zip(names[count:], [0, 0, rng.randint(1, 9)]):
            players.append(twin | {"name": name, "games": twin["games"] + more})
    rng.shuffle(players)
    rated = {player["name"] for player in players if player["rating"] is not None}
    length = 1 if single else rng.randint(9, 14) if large else rng.randint(3, 7)
    last_seen = {}
    periods = []
    for number in range(length):
        if not single and rng.random() < 0.08:
            periods.append([])
            continue
        # some players sit out a few periods in a row
        here = [name for name in active if last_seen.get(name, -1) < number]
        for name in here:
            if not single and rng.random() < 0.25:
                last_seen[name] = number + rng.randint(0, settings["grace"] + 2)
        here = [name for name in here if last_seen.get(name, -1) < number]
        periods.append(_period(rng, here, active, rated, settings["pair_limit"], large))
    if not single and rng.random() < 0.4:
        _collect_slowly(rng, active, rated, periods, settings["min_games"])
    return {"players": players, "periods": periods} | settings


def _collect_slowly(rng, active, rated, periods, needed):
    """An unrated player gets the last game needed in the last period, where an earlier opponent doesn't play."""
    unrated = [name for name in active if name not in rated]
    others = [name for name in active if name in rated]
    if not unrated or len(others) < 3 or needed < 2:
        return
    name = rng.choice(unrated)
    rng.shuffle(others)
    first, away, final = others[0], others[:2], others[2]
    for period in periods:
        period[:] = [game for game in period if name not in (game["a"], game["b"])]
    periods[-1][:] = [game for game in periods[-1] if game["a"] not in away and game["b"] not in away]
    chosen = [first] + [rng.choice(others) for _ in range(needed - 2)]
    for other in chosen:
        periods[rng.randrange(len(periods) - 1)].append(_game(rng, name, other, rng.choice([name, other, None])))
    periods[-1].append(_game(rng, name, final, rng.choice([name, final, None])))


def _rated(rng, name, base, settings):
    rating = base + 25 * rng.randint(0, 32) + (rng.randint(-12, 12) if rng.random() < 0.12 else 0)
    rating = max(0, min(4000, rating))
    top, new = settings["top"], settings["new_until"]
    peak = rng.choice([rating, rating + 1, rating + 40, top, top, top - 1, top + 60])
    games = rng.choice([new, new, new, new + 1, new - 1, new - 1, new - 3, 0, rng.randint(0, 60), 150])
    return {"name": name, "rating": rating, "peak": min(4000, max(rating, peak)), "games": max(0, games)}


def _game(rng, a, b, winner, forfeit=False):
    if rng.random() < 0.5:
        a, b = b, a
    return {"a": a, "b": b, "winner": winner, "forfeit": forfeit}


def _period(rng, here, active, rated, limit, large):
    games = []
    if len(here) >= 2:
        for _ in range(rng.randint(12, 25) if large else rng.randint(2, 7)):
            a, b = rng.sample(here, 2)
            if a not in rated and b not in rated and rng.random() < 0.6:
                continue
            times = rng.choice([1, 1, 1, 2, limit, limit + 1, limit + 2])
            strong = rng.choice([a, b, None])
            for _ in range(times):
                games.append(_game(rng, a, b, strong if rng.random() < 0.6 else rng.choice([a, b, None])))
        # an unrated player meets several rated ones
        for name in here:
            others = [other for other in here if other in rated]
            if name not in rated and others and rng.random() < 0.7:
                loses = rng.random() < 0.4
                for other in rng.sample(others, min(len(others), rng.randint(1, 3))):
                    games.append(_game(rng, name, other, other if loses else rng.choice([name, other, None])))
        rng.shuffle(games)
    # forfeits, also ahead of the games of the same pair and for players who are not here otherwise
    for _ in range(rng.choice([0, 1, 1, 2, 3])):
        if games and rng.random() < 0.4:
            game = rng.choice(games)
            a, b = game["a"], game["b"]
        else:
            a, b = rng.sample(active, 2)
        games.insert(rng.randint(0, len(games) // 2), _game(rng, a, b, a, True))
    return games[:90]
