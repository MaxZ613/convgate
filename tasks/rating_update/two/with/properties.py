"""Properties of right answers to rating_update.

Kinds: 1 a fact or bound, 2 a conserved total, 3 the effect of a change of the input.
"""
import copy
from collections import defaultdict

FIELDS = {"name", "rating", "peak", "games"}
SHIFTED = ("top", "floor")


# Reading the input

def _nearest(points):
    size = (abs(points) + 500) // 1000
    return size if points >= 0 else -size


def _score(game, name):
    """0, 1 or 2 halves of a win."""
    return 1 if game["winner"] is None else 2 if game["winner"] == name else 0


def _pairs(period):
    """{(a, b): its games that were not forfeited, in order}, with a < b."""
    pairs = defaultdict(list)
    for game in period:
        if not game["forfeit"]:
            pairs[tuple(sorted((game["a"], game["b"])))].append(game)
    return pairs


def _present(period):
    names = set()
    for game in period:
        names |= {game["winner"]} if game["forfeit"] else {game["a"], game["b"]}
    return names


def _surely_unrated(data):
    """For each period, players who can't have a rating at its start: too few games so far."""
    most = {player["name"]: 0 for player in data["players"] if player["rating"] is None}
    result = []
    for period in data["periods"]:
        unrated = {name for name, number in most.items() if number < data["min_games"]}
        result.append(unrated)
        for pair, games in _pairs(period).items():
            for name, other in (pair, pair[::-1]):
                if name in unrated and other not in unrated:
                    most[name] += min(len(games), data["pair_limit"])
    return result


def _last_played(data):
    """{name: the last period with a game of theirs that was not forfeited}"""
    return {name: i for i, period in enumerate(data["periods"]) for pair in _pairs(period) for name in pair}


def _factor(data, row):
    return 10 if row["peak"] >= data["top"] else 40 if row["games"] < data["new_until"] else 20


# One output

def check(data, output):
    # Kind 1. Output: a list with one entry per player, exactly these keys, whole numbers, null only for both.
    if type(output) is not list or len(output) != len(data["players"]):
        return "not a list with one entry per player"
    for row in output:
        if type(row) is not dict or set(row) != FIELDS or type(row["name"]) is not str or type(row["games"]) is not int:
            return "an entry has the wrong shape"
        if not (row["rating"] is None and row["peak"] is None) and not (type(row["rating"]) is type(row["peak"]) is int):
            return "rating and peak are not both whole numbers or both null"
    before = {player["name"]: player for player in data["players"]}
    after = {row["name"]: row for row in output}
    if set(after) != set(before):
        return "the names are not those of the players"
    # Kind 1. Output: the stated order.
    keys = [(1, 0, 0, row["name"]) if row["rating"] is None else (0, -row["rating"], row["games"], row["name"])
            for row in output]
    if keys != sorted(keys):
        return "the players are not in order"
    return (_bounds(data, before, after) or _first_ratings(data, before, after)
            or (_balance(data, data["periods"][0], before, after) if len(data["periods"]) == 1 else None))


def _bounds(data, before, after):
    unrated = _surely_unrated(data)
    most, gain, loss, played = defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(int)
    for i, period in enumerate(data["periods"]):
        up, down = defaultdict(int), defaultdict(int)
        for name in _present(period):
            played[name] += 1
        for pair, games in _pairs(period).items():
            for name, other in (pair, pair[::-1]):
                if other in unrated[i]:
                    continue
                limit = data["pair_limit"]
                scores = [_score(game, name) for game in games]
                most[name] += min(limit, len(games))
                up[name] += 900 * min(limit, scores.count(2)) + 400 * min(limit, scores.count(1))
                down[name] += 900 * min(limit, scores.count(0)) + 400 * min(limit, scores.count(1))
        for name in up:
            if before[name]["rating"] is not None:
                factor = _factor(data, before[name])
                gain[name] += _nearest(factor * up[name])
                loss[name] += _nearest(factor * down[name])
    for name, old in before.items():
        new = after[name]
        # Kind 1. Rated games: `games` never falls and grows by at most the games that can be rated.
        if not old["games"] <= new["games"] <= old["games"] + most[name]:
            return f"{name}: games can't be {new['games']}"
        if new["rating"] is None:
            # Kind 1. Players without a rating: a rating is never lost, and comes with min_games games.
            if old["rating"] is not None or new["games"] >= data["min_games"]:
                return f"{name} must have a rating"
            continue
        # Kind 1. Peak: the highest rating so far.
        if new["peak"] < new["rating"]:
            return f"{name}: the peak is below the rating"
        if old["rating"] is None:
            # Kind 1. Players without a rating: a rating needs at least min_games games.
            if new["games"] < data["min_games"]:
                return f"{name} has a rating after too few games"
            continue
        # Kind 1. Players with a rating: a game moves a rating by at most 900 (a draw 400) times the factor / 1000.
        # Periods without play: at most `decay` for each missed period after `grace`, and never past `floor`.
        top = old["rating"] + gain[name]
        missed = max(0, len(data["periods"]) - played[name] - data["grace"])
        low = max(old["rating"] - missed * data["decay"], min(old["rating"], data["floor"])) - loss[name]
        if not low <= new["rating"] <= top:
            return f"{name}: the rating moved too far"
        # Kind 1. Peak: it never falls and is a rating the player had.
        if not old["peak"] <= new["peak"] <= max(old["peak"], top):
            return f"{name}: the peak can't be {new['peak']}"
    return None


def _first_ratings(data, before, after):
    # Kind 1. Players without a rating: an average lies between the lowest and the highest worth, and rounded down it is
    # below the highest if they differ. For players whose games are all in the first period.
    if not data["periods"]:
        return None
    last = _last_played(data)
    for name, old in before.items():
        if old["rating"] is None and last.get(name) == 0 and after[name]["rating"] is not None:
            falls = data["decay"] > 0 and len(data["periods"]) - 1 > data["grace"]
            if reason := _between_worths(data, data["periods"][0], before, name, after[name]["rating"], falls):
                return reason
    return None


def _between_worths(data, period, start, name, rating, falls=False):
    worths = set()
    for pair, games in _pairs(period).items():
        if name in pair:
            other = start[pair[pair[0] == name]]["rating"]
            if other is not None:
                worths |= {other + 400 * (_score(game, name) - 1) for game in games[:data["pair_limit"]]}
    if not worths:
        return f"{name} has a rating without a game that counts"
    if rating > max(worths) or (len(worths) > 1 and rating == max(worths)) or (rating < min(worths) and not falls):
        return f"{name}: the first rating is not between the worths of the games"
    return None


def _balance(data, period, start, end):
    # Kind 2. Players with a rating: in each game the two scores add up to 1000 and so do the two expected scores, so the
    # changes divided by the factors add up to 0 over players who met only each other, but for one rounding per player.
    group = {name: {name} for name, row in start.items() if row["rating"] is not None}
    for a, b in _pairs(period):
        if a in group and b in group and group[a] is not group[b]:
            group[a] |= group[b]
            for name in group[b]:
                group[name] = group[a]
    for names in {id(names): names for names in group.values()}.values():
        if len(names) < 2:
            continue
        weights = {name: 40 // _factor(data, start[name]) for name in names}
        change = {name: end[name]["rating"] - start[name]["rating"] for name in names}
        if 2 * abs(sum(weights[name] * change[name] for name in names)) > sum(weights.values()):
            return f"the changes of {', '.join(sorted(names))} don't balance"
        # Kind 2. The same for two players with the same factor: halves are rounded away from zero on both sides.
        if len(names) == 2 and len(set(weights.values())) == 1 and sum(change.values()):
            return f"the changes of {' and '.join(sorted(names))} are not opposite"
    return None


# Changed inputs

def changes(data, rng):
    result = [("other results, rearranged", _rearranged(data, rng))]
    if len(data["periods"]) < 24 and len(data["players"]) > 1:
        result.append(("one more period", _one_more(data, rng)))
    return result


def compare(name, data, output, changed, changed_output):
    old = {row["name"]: row for row in output}
    new = {row["name"]: row for row in changed_output}
    if name == "one more period":
        return _compare_one_more(data, old, changed, new)
    return _compare_rearranged(data, old, changed, new)


def _one_more(data, rng):
    changed = copy.deepcopy(data)
    names = [player["name"] for player in data["players"]]
    rng.shuffle(names)
    limit, period = data["pair_limit"], []

    def play(a, b):
        winner, same = rng.choice([a, b, None]), rng.random() < 0.6
        for _ in range(rng.choice([1, limit, limit, limit + 1, limit + 2])):
            pair = [a, b] if rng.random() < 0.5 else [b, a]
            period.append({"a": pair[0], "b": pair[1], "winner": winner if same else rng.choice([a, b, None]),
                           "forfeit": False})

    def forfeit(a, b):
        period.append({"a": a, "b": b, "winner": rng.choice([a, b]), "forfeit": True})

    while len(names) > 1 and len(period) < 50:
        a, b = names.pop(), names.pop()
        kind = rng.random()
        if kind < 0.65:
            if rng.random() < 0.3:
                forfeit(a, b)
            play(a, b)
            if names and rng.random() < 0.2:
                play(a, names.pop())
        elif kind < 0.85:
            forfeit(a, b)
    changed["periods"].append(period)
    return changed


def _compare_one_more(data, old, changed, new):
    period, limit = changed["periods"][-1], data["pair_limit"]
    present = _present(period)
    away = dict.fromkeys(old, 0)
    for games in data["periods"]:
        there = _present(games)
        away = {name: 0 if name in there else number + 1 for name, number in away.items()}
    counts, low, high = defaultdict(int), defaultdict(int), defaultdict(int)
    for pair, games in _pairs(period).items():
        for name, other in (pair, pair[::-1]):
            mine, theirs = old[name]["rating"], old[other]["rating"]
            if theirs is None:
                continue
            counts[name] += min(limit, len(games))
            if mine is not None:
                for game in games[:limit]:
                    middle = 500 * (_score(game, name) - 1)
                    low[name] += middle - (400 if mine > theirs else 0)
                    high[name] += middle + (0 if mine > theirs else 400)
    for name, was in old.items():
        now = new[name]
        # Kind 3. Rated games: the first pair_limit games of a pair in the added period are added to `games`, but not
        # forfeited ones, and not games against a player without a rating (for a player without one: they are not rated).
        if now["games"] != was["games"] + counts[name]:
            return f"{name}: the added period changes games wrongly"
        if was["rating"] is None:
            # Kind 3. Players without a rating: they get one with min_games games, not before, and it is the first peak.
            if (now["rating"] is not None) != (now["games"] >= data["min_games"]):
                return f"{name}: a rating too early or too late"
            if now["peak"] != now["rating"]:
                return f"{name}: the first peak is not the first rating"
            # Kind 1. Players without a rating: an average lies between the lowest and the highest worth.
            if now["rating"] is not None and was["games"] == 0:
                if reason := _between_worths(data, period, old, name, now["rating"]):
                    return reason
            continue
        change = now["rating"] - was["rating"]
        if counts[name]:
            # Kind 1. Players with a rating: the expected score is 500 to 900 for the higher rated player and 100 to 500
            # for the other one, which bounds the change.
            factor = _factor(data, was)
            if not _nearest(factor * low[name]) <= change <= _nearest(factor * high[name]):
                return f"{name}: the added games can't change the rating by {change}"
        elif name in present or away[name] < data["grace"] or was["rating"] <= data["floor"]:
            # Kind 3. Periods without play: no loss for who takes part, within `grace`, or at or below `floor`.
            if change:
                return f"{name}: the added period must not change the rating"
        # Kind 3. Periods without play: one more missed period after `grace` costs `decay` points, down to `floor`.
        elif now["rating"] != max(data["floor"], was["rating"] - data["decay"]):
            return f"{name}: the added period without play must cost decay points"
        # Kind 3. Peak: raised at the end of the added period if the new rating is higher.
        if now["peak"] != max(was["peak"], now["rating"]):
            return f"{name}: the peak after the added period is wrong"
    return _balance(data, period, old, new)


def _rearranged(data, rng):
    changed = copy.deepcopy(data)
    limit = data["pair_limit"]
    unrated, last = _surely_unrated(data), _last_played(data)
    rated = {player["name"] for player in data["players"] if player["rating"] is not None}
    names = [player["name"] for player in data["players"]]
    for i, period in enumerate(changed["periods"]):
        pairs = _pairs(period)
        for pair, games in pairs.items():
            for j, game in enumerate(games):
                ends = [name for name in pair if last[name] == i]
                free = j >= limit or unrated[i].issuperset(pair)
                counts = (rated.issuperset(pair) and len(ends) == 2) or any(
                    name in unrated[i] and other in rated and name in ends for name, other in (pair, pair[::-1]))
                if (free and rng.random() < 0.7) or (counts and rng.random() < 0.4):
                    game["winner"] = rng.choice([*pair, None])
        playing = {name for pair in pairs for name in pair}
        kept = [game for game in period if game["forfeit"] and not (game["winner"] in playing and rng.random() < 0.5)]
        queues = []
        for pair, games in pairs.items():
            games = list(games)
            if len(games) >= limit or unrated[i].issuperset(pair):
                games += [_game(rng, *pair) for _ in range(rng.choice([0, 1, 2]))]
            if len(games) <= limit:
                rng.shuffle(games)
            queues.append(games)
        idle = sorted(unrated[i])
        if len(idle) > 1 and rng.random() < 0.5:
            pair = rng.sample(idle, 2)
            if tuple(sorted(pair)) not in pairs:
                queues.append([_game(rng, *pair)])
        harmless = sorted(_present(period) | unrated[i])
        if harmless and len(names) > 1:
            for _ in range(rng.choice([0, 1, 2, 3])):
                winner = rng.choice(harmless)
                loser = rng.choice([name for name in names if name != winner])
                kept.append({"a": winner, "b": loser, "winner": winner, "forfeit": True})
        queues += [[game] for game in kept]
        if sum(map(len, queues)) > 100:
            continue
        order = [k for k, queue in enumerate(queues) for _ in queue]
        rng.shuffle(order)
        heads = [iter(queue) for queue in queues]
        period[:] = [next(heads[k]) for k in order]
        for game in period:
            if rng.random() < 0.5:
                game["a"], game["b"] = game["b"], game["a"]
    rng.shuffle(changed["players"])
    values = [data[key] for key in SHIFTED] + [p[key] for p in data["players"] for key in ("rating", "peak") if p[key] is not None]
    shift = rng.choice([0, rng.randint(-min(values), 4000 - max(values))])
    for key in SHIFTED:
        changed[key] += shift
    for player in changed["players"]:
        if player["rating"] is not None:
            player["rating"] += shift
            player["peak"] += shift
    return changed


def _game(rng, a, b):
    return {"a": a, "b": b, "winner": rng.choice([a, b, None]), "forfeit": False}


def _compare_rearranged(data, old, changed, new):
    shift, limit = changed["floor"] - data["floor"], data["pair_limit"]
    before = {player["name"]: player for player in data["players"]}
    unrated = _surely_unrated(data)
    moved, when = defaultdict(int), {}
    for i, (period, other_period) in enumerate(zip(data["periods"], changed["periods"])):
        others = _pairs(other_period)
        for pair, games in _pairs(period).items():
            if unrated[i].issuperset(pair):
                continue
            for name, other in (pair, pair[::-1]):
                units = (sum(_score(game, name) for game in others[pair][:limit])
                         - sum(_score(game, name) for game in games[:limit]))
                if units and (before[name]["rating"] is None or before[other]["rating"] is not None):
                    moved[name] += units
                    when[name] = i
    for name, was in old.items():
        now = new[name]
        rating, peak = now["rating"], now["peak"]
        if rating is not None:
            rating, peak = rating - shift, peak - shift
        # Kind 3. Rated games, Input: other results in the same games leave `games` as it is, and so do games and forfeits
        # that are not rated, a new order of the players, of a and b, or of games of different pairs.
        if now["games"] != was["games"] or (rating is None) != (was["rating"] is None):
            return f"{name}: games or having a rating must not change"
        if rating is None:
            continue
        if not moved[name]:
            # Kind 3. The same, for ratings and peaks, of everyone whose own rated results are the same and who meets nobody
            # with other results later. Ratings only enter as differences, so a shift of all of them is a shift of the answer.
            if (rating, peak) != (was["rating"], was["peak"]):
                return f"{name}: rating and peak must stay the same but for the shift"
            continue
        if reason := _other_result(data, before[name], was, rating, peak, moved[name], when[name]):
            return f"{name}: {reason}"
    return None


def _other_result(data, start, was, rating, peak, units, i):
    sign = 1 if units > 0 else -1
    change = sign * (rating - was["rating"])
    # Kind 3. Scores: a better result never gives a lower rating or peak, a worse one never a higher one.
    if change < 0 or sign * (peak - was["peak"]) < 0:
        return "a better result can't lower the rating, nor a worse one raise it"
    if data["decay"] and len(data["periods"]) - 1 - i > data["grace"]:
        return None
    if start["rating"] is None:
        # Kind 3. Players without a rating: half a win more is worth 400 more, shared by all collected games.
        total, number = 400 * abs(units), was["games"]
        if not total // number <= change <= -(-total // number):
            return "the first rating changes wrongly with a result"
        # Kind 3. Peak: the first peak is the first rating.
        return None if peak == rating else "the first peak is not the first rating"
    # Kind 3. Factor: half a win more is 500 points more, times the factor. One more only if a half on one side of zero
    # moves to the other side, as halves are rounded away from zero.
    if i == 0 or start["peak"] >= data["top"]:
        factors = {_factor(data, start)}
    else:
        factors = {20, 40} if was["peak"] < data["top"] else {10, 20, 40}
        if start["games"] >= data["new_until"]:
            factors.discard(40)
        elif was["games"] < data["new_until"]:
            factors.discard(20)
    crossed = i > 0 or sign * (was["rating"] - start["rating"]) < 0 < sign * (rating - start["rating"])
    if not any(change - factor * abs(units) // 2 in ((0, 1) if crossed else (0,)) for factor in factors):
        return "the rating changes wrongly with a result"
    # Kind 3. Peak: raised if the new rating is higher.
    if sign > 0 and peak != max(was["peak"], rating):
        return "the peak is not raised with the rating"
    return None
