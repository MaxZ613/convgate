"""Properties of right answers to rating_update. The kinds are those of the brief: 1 a fact or bound, 2 a conserved total,
3 the effect of a known change of the input."""
import copy
from collections import Counter

MOST_PERIODS, MOST_GAMES, MOST_PLAYERS, MOST_LIMIT, MOST_RATING = 24, 100, 40, 20, 4000


def check(data, output):
    # Kind 1. Output: a list with one entry per player, with exactly the keys shown; numbers are integers.
    if type(output) is not list or len(output) != len(data["players"]):
        return "the output is not a list with one entry per player"
    for row in output:
        if type(row) is not dict or set(row) != {"name", "rating", "peak", "games"}:
            return "an entry does not have exactly the four keys"
        if type(row["games"]) is not int or any(type(row[k]) is not int and row[k] is not None for k in ("rating", "peak")):
            return "a number is not an integer"
        if (row["rating"] is None) != (row["peak"] is None):
            return "only one of rating and peak is null"
    before = {player["name"]: player for player in data["players"]}
    if {row["name"] for row in output} != set(before):
        return "the names are not those of the players"
    # Kind 1. Output: rated players first, by rating (highest first), games (fewest first) and name; then the others by name.
    order = [(0, -r["rating"], r["games"], r["name"]) if r["rating"] is not None else (1, 0, 0, r["name"]) for r in output]
    if order != sorted(order):
        return "the entries are in the wrong order"
    most = _most_games(data)
    for row in output:
        name, old = row["name"], before[row["name"]]
        # Kind 1. Rated games: forfeited games are not rated, and at most `pair_limit` between two players in a period.
        if not old["games"] <= row["games"] <= old["games"] + most[name]:
            return f"{name} has an impossible number of games"
        if row["rating"] is None:
            # Kind 1. Players without a rating: they get one once `min_games` games are collected, and nobody loses it.
            if old["rating"] is not None or row["games"] >= data["min_games"]:
                return f"{name} should have a rating"
            continue
        # Kind 1. Peak: the highest rating so far.
        if row["peak"] < row["rating"]:
            return f"{name} has a peak below the rating"
        if old["rating"] is None:
            # Kind 1. Players without a rating: at least `min_games` games are needed.
            if row["games"] < data["min_games"]:
                return f"{name} has a rating after too few games"
        elif row["peak"] < old["peak"]:
            # Kind 1. Peak: it is only ever raised.
            return f"{name} has a lower peak than before"
        elif not most[name]:
            # Kind 1. Periods without play: without rated games a rating can only fall, and not below `floor`.
            if not min(old["rating"], data["floor"]) <= row["rating"] <= old["rating"] or row["peak"] != old["peak"]:
                return f"{name} has no rated games but an impossible rating or peak"
    return None


def changes(data, rng):
    found = [("same", _same(data, rng)), ("final", _final(data, rng)), ("tail", _tail(data, rng)), ("flip", _flip(data, rng))]
    others = [("scale", _scale(data)), ("opponents", _opponents(data, rng)), ("shift", _shift(data, rng))]
    others = [change for change in others if change[1]]
    if others:
        found.append(rng.choice(others))
    return [change for change in found if change[1]]


def compare(name, data, output, changed, changed_output):
    old, new = _rows(output), _rows(changed_output)
    return COMPARE[name](data, output, old, changed, changed_output, new)


# --- helpers

def _rows(output):
    return {row["name"]: row for row in output}


def _pair(game):
    return frozenset((game["a"], game["b"]))


def _playing(period):
    """Who takes part: both players of a game, but only the winner of a forfeited one."""
    return {name for g in period for name in ([g["winner"]] if g["forfeit"] else [g["a"], g["b"]])}


def _most_games(data):
    most = Counter()
    for period in data["periods"]:
        for pair, count in Counter(_pair(g) for g in period if not g["forfeit"]).items():
            for name in pair:
                most[name] += min(count, data["pair_limit"])
    return most


def _forfeit(rng, winner, loser):
    a, b = rng.sample([winner, loser], 2)
    return {"a": a, "b": b, "winner": winner, "forfeit": True}


def _game(rng, me, other, result):
    a, b = rng.sample([me, other], 2)
    return {"a": a, "b": b, "winner": {1: me, 0: None, -1: other}[result], "forfeit": False}


def _factors(data, start_peak, start_games):
    return 10 if start_peak >= data["top"] else 40 if start_games < data["new_until"] else 20


# --- same: things that have no effect, and newcomers who only meet each other

def _same(data, rng):
    changed = copy.deepcopy(data)
    names = [player["name"] for player in data["players"]]
    for period in changed["periods"]:
        limit = data["pair_limit"]
        counts = Counter(_pair(g) for g in period if not g["forfeit"])
        for pair in sorted((sorted(p) for p, count in counts.items() if count >= limit)):
            if len(period) < MOST_GAMES and rng.random() < 0.6:
                period.append(_game(rng, *pair, rng.choice([1, 0, -1])))
        here = _playing(period)
        away = [name for name in names if name not in here]
        for _ in range(rng.randint(0, 2)):
            if here and len(names) > 1 and len(period) < MOST_GAMES:
                winner = rng.choice(sorted(here))
                loser = rng.choice(away if away and rng.random() < 0.7 else [n for n in names if n != winner])
                period.insert(rng.randint(0, len(period)), _forfeit(rng, winner, loser))
    _newcomers(changed, rng)
    rng.shuffle(changed["players"])
    changed["periods"] = [_reordered(period, rng) for period in changed["periods"]]
    return changed


def _reordered(period, rng):
    """Another order and other sides, but the games of the same two players stay in their order."""
    waiting = {}
    for game in period:
        waiting.setdefault(_pair(game), []).append(game)
    mixed = [_pair(game) for game in period]
    rng.shuffle(mixed)
    result = [dict(waiting[pair].pop(0)) for pair in mixed]
    for game in result:
        if rng.random() < 0.5:
            game["a"], game["b"] = game["b"], game["a"]
    return result


def _newcomers(changed, rng):
    """Two rated players, one rating point apart, and two without a rating, who only play among themselves."""
    periods, limit, need = changed["periods"], changed["pair_limit"], changed["min_games"]
    if not periods or len(changed["players"]) + 4 > MOST_PLAYERS:
        return
    taken = {player["name"] for player in changed["players"]}
    low, high, fresh, idle = rng.sample([x + y for x in "nq" for y in "abcdefghijklmnopqrstuvwxyz" if x + y not in taken], 4)
    level = rng.choice([rng.randint(0, 399), rng.randint(400, 3999)])
    balanced = rng.random() < 0.5
    total = need + need % 2 if balanced else need
    results = [1] * (total // 2) + [-1] * (total // 2) if balanced else [rng.choice([1, 0, -1])] * total
    games, done = [], 0
    for i in range(len(periods)):
        left = total - done
        last = left <= 2 * limit and (i == len(periods) - 1 or rng.random() < 0.5)
        count = left if last else rng.randint(0, min(2 * limit, need - 1 - done))
        to_low = min(limit, (count + 1) // 2 if done == 0 else rng.randint(max(0, count - limit), min(limit, count)))
        batch = [_game(rng, fresh, low if k < to_low else high, results[done + k]) for k in range(count)]
        batch += [_forfeit(rng, low, idle), _forfeit(rng, high, idle)]
        if i == 0:
            batch.append(_game(rng, fresh, idle, rng.choice([1, 0, -1])))
        games.append(batch)
        done += count
        if last:
            break
    if any(len(period) + len(batch) > MOST_GAMES for period, batch in zip(periods, games)):
        return
    for period, batch in zip(periods, games):
        period += batch
    played = rng.choice([0, 5, 40])
    for name, rating in ((low, level), (high, level + 1)):
        changed["players"].append({"name": name, "rating": rating, "peak": rating, "games": played})
    for name in (fresh, idle):
        changed["players"].append({"name": name, "rating": None, "peak": None, "games": 0})


def _compare_same(data, output, old, changed, changed_output, new):
    # Kind 3. No effect: the order of `players`, the order of games of different pairs (all calculations use the ratings at
    # the start), which player is `a`, games after the first `pair_limit` of a pair, a forfeited game (not rated) whose
    # winner plays in that period anyway, and games among other players only.
    if [row for row in changed_output if row["name"] in old] != output:
        return "changes without an effect on these players changed their results"
    added = [player for player in changed["players"] if player["name"] not in old]
    if not added:
        return None
    low, high = sorted((p for p in added if p["rating"] is not None), key=lambda p: p["rating"])
    rated = {low["name"], high["name"]}
    games = [(i, g) for i, period in enumerate(changed["periods"]) for g in period
             if not g["forfeit"] and _pair(g) & rated]
    # Kind 3. Rated games against an opponent without a rating change neither the rating nor `games`. The added rated players
    # take part until the last of these periods.
    until = max(i for i, period in enumerate(changed["periods"]) if _playing(period) & rated)
    for player in (low, high):
        row = new[player["name"]]
        if (row["peak"], row["games"]) != (player["peak"], player["games"]):
            return "games against a player without a rating changed the peak or the games"
        if until == len(changed["periods"]) - 1 and row["rating"] != player["rating"]:
            return "games against a player without a rating changed the rating"
    fresh = {name for _, g in games for name in _pair(g) - rated}
    for player in added:
        row = new[player["name"]]
        if player["name"] in fresh:
            # Kind 3. The added games are collected over the periods and become the player's `games`.
            if row["games"] != len(games):
                return "the collected games of an added player are not those that were added"
            if len(games) >= changed["min_games"]:
                # Kind 3. The added games are worth the opponent's rating plus 400 for a win and minus 400 for a loss. They
                # are all alike, or as many wins as losses; the opponents are one point apart, and it is rounded down.
                results = {0 if g["winner"] is None else -1 if g["winner"] in rated else 1 for _, g in games}
                worth = low["rating"] + (400 * results.pop() if len(results) == 1 else 0)
                if row["peak"] != worth:
                    return "the first rating of an added player is not the worth of the added games"
        elif player["name"] not in rated and (row["games"], row["rating"]) != (0, None):
            # Kind 3. Games in which both players have no rating, and forfeited games, are not rated.
            return "games that are not rated were collected"
    return None


# --- final: one more period, in which everybody meets at most one opponent

def _final(data, rng):
    if len(data["players"]) < 2 or len(data["periods"]) >= MOST_PERIODS:
        return None
    names = [player["name"] for player in data["players"]]
    rng.shuffle(names)
    met = Counter(tuple(sorted(_pair(g))) for period in data["periods"] for g in period if not g["forfeit"])
    if met and rng.random() < 0.5:
        pair = max(sorted(met), key=lambda p: met[p])
        names = [*pair, *(name for name in names if name not in pair)]
    period = []
    for me, other in zip(names[::2], names[1::2]):
        result = rng.choice([1, 1, 0, -1, -1])
        copies = min(rng.randint(1, data["pair_limit"] + 1), MOST_GAMES // (len(names) // 2) - 1)
        period += [_game(rng, me, other, result) for _ in range(copies)]
    if len(names) % 2:
        period.append(_forfeit(rng, names[-1], names[0]))
    changed = copy.deepcopy(data)
    changed["periods"].append(period)
    return changed


def _compare_final(data, output, old, changed, changed_output, new):
    period = changed["periods"][-1]
    copies = Counter(_pair(g) for g in period if not g["forfeit"])
    winners = {_pair(g): g["winner"] for g in period if not g["forfeit"]}
    paired = {name for pair in copies for name in pair}
    for name, row in old.items():
        # Kind 3. The winner of a forfeited game takes part, and the game is not rated: no effect.
        if name not in paired and new[name] != row:
            return f"{name} only won a forfeited game in the added period, but changed"
    for pair, count in copies.items():
        count, winner = min(count, data["pair_limit"]), winners[pair]
        names = sorted(pair, key=lambda name: old[name]["rating"] is None)
        first, second = (old[name] for name in names)
        after = [new[name] for name in names]
        if first["rating"] is None:
            # Kind 3. Games in which both players have no rating are not rated: no effect.
            if after != [first, second]:
                return "a game between two players without a rating had an effect"
            continue
        if second["rating"] is None:
            # Kind 3. Games against an opponent without a rating change neither the rating nor `games`.
            if after[0] != first:
                return "games against a player without a rating had an effect on the rated player"
            # Kind 3. The added games, up to `pair_limit`, are collected.
            if after[1]["games"] != second["games"] + count:
                return "the added games were not collected"
            # Kind 3. The first added games, all alike, are each worth the opponent's rating plus or minus 400, or that.
            if second["games"] == 0 and after[1]["rating"] is not None:
                worth = first["rating"] + (0 if winner is None else 400 if winner == second["name"] else -400)
                if (after[1]["rating"], after[1]["peak"]) != (worth, worth):
                    return "the first rating is not the worth of the only games"
            continue
        moves, factors = [], []
        for row, other, now in ((first, second, after[0]), (second, first, after[1])):
            # Kind 3. All other rated games, up to `pair_limit`, are added to `games`.
            if now["games"] != row["games"] + count:
                return f"{row['name']} did not get the added games"
            # Kind 3. A peak is raised at the end of a period if the new rating is higher.
            if now["peak"] != max(row["peak"], now["rating"]):
                return f"{row['name']} has a wrong peak after the added period"
            factor = _factors(data, row["peak"], row["games"])
            # Kind 1. Bounds on a change: a difference counts as 400 at most, so a game is worth 100 to 900 points to its
            # winner, -400 to 400 in a draw, and the higher rated player can't gain more than for equal ratings.
            middle = 0 if winner is None else 500 if winner == row["name"] else -500
            least = middle - (400 if row["rating"] >= other["rating"] else 0)
            most = middle + (400 if row["rating"] <= other["rating"] else 0)
            move = now["rating"] - row["rating"]
            if not least * count * factor <= move * 1000 <= most * count * factor:
                return f"the rating of {row['name']} moved out of bounds in the added period"
            moves.append(move)
            factors.append(factor)
        # Kind 2. What one player gains over the expected score the other loses, so the changes, each divided by its factor,
        # cancel, up to one rounding for each player. With the same factor they cancel exactly.
        if factors[0] == factors[1] and sum(moves):
            return "the changes of two players with the same factor do not cancel"
        if 2 * abs(moves[0] * factors[1] + moves[1] * factors[0]) > sum(factors):
            return "the changes of two players do not cancel"
    return None


# --- tail: more periods, in which nothing is rated

def _tail(data, rng):
    names = [player["name"] for player in data["players"]]
    room = MOST_PERIODS - len(data["periods"])
    if not room:
        return None
    added = []
    if len(names) > 1 and rng.random() < 0.35:
        order = rng.sample(names, len(names))
        added.append([_forfeit(rng, winner, loser) for winner, loser in zip(order, order[1:] + order[:1])])
    length = max(1, data["grace"] + rng.choice([0, 1, 1, 2, 3]))
    pair = rng.sample(names, 2) if len(names) > 1 and rng.random() < 0.6 else None
    added += [[_forfeit(rng, *pair)] if pair else [] for _ in range(length)]
    changed = copy.deepcopy(data)
    changed["periods"] += added[:room]
    return changed


def _compare_tail(data, output, old, changed, changed_output, new):
    periods, before = changed["periods"], len(data["periods"])
    added = len(periods) - before
    playing = [_playing(period) for period in periods]
    for name, row in old.items():
        now = new[name]
        # Kind 3. Forfeited games are not rated, and a loss of points raises no peak.
        if (now["games"], now["peak"]) != (row["games"], row["peak"]):
            return f"{name} has other games or another peak after periods without rated games"
        if row["rating"] is None:
            continue
        # Kind 3. In each period after the first `grace` of a row without taking part a player loses `decay` points, down to
        # `floor`. The winner of a forfeited game takes part, the loser doesn't.
        last = max((i for i, here in enumerate(playing) if name in here), default=-1)
        fewest = max(0, len(periods) - 1 - max(last, before - 1) - data["grace"])
        most = fewest if last >= max(0, before - 1) else added
        least, highest = (_fallen(row["rating"], times, data) for times in (most, fewest))
        if not least <= now["rating"] <= highest:
            return f"{name} lost a wrong number of points in the added periods"
    return None


def _fallen(rating, times, data):
    return rating if rating <= data["floor"] else max(data["floor"], rating - times * data["decay"])


# --- flip: another result for some games of the last period

def _flip(data, rng):
    if not data["periods"]:
        return None
    rated = {player["name"] for player in data["players"] if player["rating"] is not None}
    changed, seen, used = copy.deepcopy(data), Counter(), set()
    able = []
    for game in changed["periods"][-1]:
        if not game["forfeit"] and _pair(game) <= rated:
            seen[_pair(game)] += 1
            if seen[_pair(game)] <= data["pair_limit"]:
                able.append(game)
    rng.shuffle(able)
    for game in able:
        if not _pair(game) & used:
            used |= _pair(game)
            results = [game["a"], game["b"]] if rng.random() < 0.8 else [game["a"], game["b"], None]
            game["winner"] = rng.choice([result for result in results if result != game["winner"]])
    return changed if able else None


def _compare_flip(data, output, old, changed, changed_output, new):
    points = Counter()
    for game, other in zip(data["periods"][-1], changed["periods"][-1]):
        for name in _pair(game):
            points[name] += _points(other, name) - _points(game, name)
    start = {player["name"]: player for player in data["players"]}
    for name, row in old.items():
        now = new[name]
        if now["games"] != row["games"]:
            return f"{name} has another number of games after a change of results"
        if not points[name]:
            # Kind 3. All calculations use the ratings at the start of the period: no effect on the others.
            if now != row:
                return f"{name} changed after a change of results in games of others"
            continue
        # Kind 3. The points of a result, times the factor and divided by 1000, are added to the rating; 1 for the rounding.
        # The factor is one that the player can have: a peak and `games` never fall.
        only = len(data["periods"]) == 1
        peaks = {start[name]["peak"], start[name]["peak"] if only else row["peak"]}
        games = {start[name]["games"], start[name]["games"] if only else row["games"]}
        factors = {_factors(data, peak, count) for peak in peaks for count in games}
        move = now["rating"] - row["rating"]
        if all(abs(1000 * move - points[name] * factor) > 1000 for factor in factors):
            return f"the rating of {name} doesn't follow the change of a result"
    return None


def _points(game, name):
    return 500 if game["winner"] is None else 1000 if game["winner"] == name else 0


# --- scale: the only period, with every game three times

def _scale(data):
    if len(data["periods"]) != 1 or not 0 < 3 * len(data["periods"][0]) <= MOST_GAMES:
        return None
    if 3 * max(data["min_games"], data["pair_limit"]) > MOST_LIMIT:
        return None
    changed = copy.deepcopy(data)
    changed["min_games"] *= 3
    changed["pair_limit"] *= 3
    changed["periods"] = [[dict(game) for game in data["periods"][0] for _ in range(3)]]
    return changed


def _compare_scale(data, output, old, changed, changed_output, new):
    here = _playing(data["periods"][0])
    for player in data["players"]:
        name, row, now = player["name"], old[player["name"]], new[player["name"]]
        # Kind 3. With `pair_limit` three times as high, three times as many games are rated.
        if now["games"] - player["games"] != 3 * (row["games"] - player["games"]):
            return f"{name} doesn't have three times as many new games"
        if player["rating"] is None or name not in here:
            # Kind 3. An average stays the same if every game is there three times; so does the loss of who doesn't take part.
            if (now["rating"], now["peak"]) != (row["rating"], row["peak"]):
                return f"{name} has another rating with every game three times"
            continue
        # Kind 3. The sum is three times as large, and each of the two changes is rounded once.
        once, thrice = row["rating"] - player["rating"], now["rating"] - player["rating"]
        if abs(thrice - 3 * once) > 1:
            return f"the change of {name} isn't three times as large"
    return None


# --- opponents: in the only period, one opponent of a player goes up and another one down by the same

def _opponents(data, rng):
    if len(data["periods"]) != 1:
        return None
    players = {player["name"]: player for player in data["players"] if player["rating"] is not None}
    counts = Counter(_pair(g) for g in data["periods"][0] if not g["forfeit"] and _pair(g) <= set(players))
    options = []
    for me in sorted(players):
        met = [(name, min(counts[frozenset((me, name))], data["pair_limit"])) for name in sorted(players) if name != me]
        met = [(name, count) for name, count in met if count
               and abs(players[name]["rating"] - players[me]["rating"]) < 400]
        options += [(me, one, two) for one, n in met for two, m in met if one != two and n == m]
    if not options:
        return None
    me, one, two = rng.choice(options)
    mine, up, down = players[me]["rating"], players[one]["rating"], players[two]["rating"]
    most = min(mine + 400 - up, MOST_RATING - up, down - mine + 400, down)
    if most < 1:
        return None
    step = rng.randint(1, min(most, 60))
    changed = copy.deepcopy(data)
    for player in changed["players"]:
        if player["name"] in (one, two):
            player["rating"] += step if player["name"] == one else -step
            player["peak"] = max(player["peak"], player["rating"])
    return changed


def _compare_opponents(data, output, old, changed, changed_output, new):
    # Kind 3. The expected scores are added up before the only rounding, so what one opponent's rating adds the other's takes
    # away. No effect on a player who met both equally often, with differences of at most 400.
    one, two = [p["name"] for p, q in zip(data["players"], changed["players"]) if p["rating"] != q["rating"]]
    limit = data["pair_limit"]
    games = Counter(_pair(g) for g in data["periods"][0] if not g["forfeit"])
    now = {player["name"]: player["rating"] for player in changed["players"]}
    for player in data["players"]:
        name, rating = player["name"], player["rating"]
        if name in (one, two) or rating is None:
            continue
        met = [min(limit, games[frozenset((name, other))]) for other in (one, two)]
        then = {p["name"]: p["rating"] for p in data["players"]}
        near = all(abs(ratings[other] - rating) <= 400 for ratings in (then, now) for other in (one, two))
        if met[0] == met[1] and (near or not met[0]) and new[name] != old[name]:
            return f"{name} changed although the ratings of the opponents have the same sum"
    return None


# --- shift: all ratings higher or lower by the same

def _shift(data, rng):
    values = [player[key] for player in data["players"] for key in ("rating", "peak") if player[key] is not None]
    values += [data["top"], data["floor"]]
    low, high = -min(values), MOST_RATING - max(values)
    step = low if low and rng.random() < 0.3 else rng.randint(low, high)
    if not step:
        return None
    changed = copy.deepcopy(data)
    changed["top"] += step
    changed["floor"] += step
    for player in changed["players"]:
        if player["rating"] is not None:
            player["rating"] += step
            player["peak"] += step
    return changed


def _compare_shift(data, output, old, changed, changed_output, new):
    # Kind 3. Only differences between ratings, averages of them and comparisons with `top` and `floor` count, so every
    # rating and peak moves by the same.
    step = changed["top"] - data["top"]
    moved = [{**row, "rating": row["rating"] + step, "peak": row["peak"] + step} if row["rating"] is not None else row
             for row in output]
    return None if changed_output == moved else "the ratings didn't all move by the same as those in the input"


COMPARE = {"same": _compare_same, "final": _compare_final, "tail": _compare_tail, "flip": _compare_flip,
           "scale": _compare_scale, "opponents": _compare_opponents, "shift": _compare_shift}
