"""Properties of a right answer. Each comment gives the kind (1 fact or bound, 2 conserved total, 3 known change) and the rule."""
import copy
from collections import Counter

KEYS = {"name", "rating", "peak", "games"}
MOST_PERIODS, MOST_GAMES, MOST_PLAYERS = 24, 100, 40


def check(data, output):
    # Kind 1. Output: a list with one entry per player, exactly the keys shown, whole numbers, null for no rating.
    if type(output) is not list or len(output) != len(data["players"]):
        return "not a list with one entry per player"
    for row in output:
        if type(row) is not dict or set(row) != KEYS or type(row["name"]) is not str or type(row["games"]) is not int:
            return "an entry has the wrong keys or types"
        if any(type(row[key]) is not int and row[key] is not None for key in ("rating", "peak")):
            return "a rating or peak is neither a whole number nor null"
        if (row["rating"] is None) != (row["peak"] is None):
            return "only one of rating and peak is null"
    if sorted(row["name"] for row in output) != sorted(player["name"] for player in data["players"]):
        return "the names are not those of the players"

    # Kind 1. Output: the order of the list.
    if [row["name"] for row in output] != [row["name"] for row in sorted(output, key=_place)]:
        return "the entries are in the wrong order"

    before = _rows(data["players"])
    played = Counter(name for games in data["periods"] for game in games if not game["forfeit"]
                     for name in (game["a"], game["b"]))
    for row in output:
        name, old = row["name"], before[row["name"]]
        # Kind 1. Rated games: forfeited games are not rated, so there can't be more new games than games that took place.
        if not old["games"] <= row["games"] <= old["games"] + played[name]:
            return f"{name}: games is out of bounds"
        if old["rating"] is None:
            # Kind 1. Players without a rating: a first rating takes at least min_games games.
            if row["rating"] is not None and row["games"] < data["min_games"]:
                return f"{name}: has a rating with too few games"
            # Kind 1. Players without a rating: nobody goes on without one after min_games collected games.
            if row["rating"] is None and row["games"] >= data["min_games"]:
                return f"{name}: has enough games but no rating"
        elif row["rating"] is None:
            return f"{name}: lost the rating"
        if row["rating"] is None:
            continue
        # Kind 1. Peak: never below the rating.
        if row["peak"] < row["rating"]:
            return f"{name}: peak is below the rating"
        if old["rating"] is None:
            continue
        # Kind 1. Peak: it is only ever raised.
        if row["peak"] < old["peak"]:
            return f"{name}: peak went down"
        # Kind 1. Players with a rating: a game is at most 900 points from the expected score, times the largest factor
        # the player can still have (a peak and a number of games never go down).
        factor = 10 if old["peak"] >= data["top"] else 20 if old["games"] >= data["new_until"] else 40
        most = factor * 9 // 10 * played[name]
        if row["rating"] > old["rating"] + most or row["peak"] > max(old["peak"], old["rating"] + most):
            return f"{name}: gained more than the games allow"
        # Kind 1. The same bound downwards, with at most `decay` lost per period.
        if row["rating"] < old["rating"] - most - data["decay"] * len(data["periods"]):
            return f"{name}: lost more than the games and breaks allow"
        # Kind 1. Periods without play: the loss stops at floor.
        if not played[name] and row["rating"] < min(old["rating"], data["floor"]):
            return f"{name}: fell below the floor without playing"
    return _totals(data, output, before)


def _totals(data, output, before):
    if any(player["rating"] is None for player in data["players"]):
        return None
    # Kind 2. Players with a rating: a rated game between two of them is added to the games of both.
    if sum(row["games"] - before[row["name"]]["games"] for row in output) % 2:
        return "the new games of all players are not an even number"
    # Kind 2. Players with a rating: what one scores above the expected score, the other scores below it. With one factor
    # for all, the ratings keep their total, but for half a point of rounding per player and period, and for decay.
    top, old = data["top"], before.values()
    same = all(player["peak"] >= top for player in old) or all(row["peak"] < top for row in output) and (
        all(player["games"] >= data["new_until"] for player in old)
        or all(row["games"] < data["new_until"] for row in output))
    if same:
        drift = 2 * sum(row["rating"] - before[row["name"]]["rating"] for row in output)
        slack = len(output) * len(data["periods"])
        if drift > slack or (drift < -slack and (not data["decay"] or len(data["periods"]) <= data["grace"])):
            return "the ratings don't keep their total"
    return None


def _place(row):
    if row["rating"] is None:
        return (1, 0, 0, row["name"])
    return (0, -row["rating"], row["games"], row["name"])


def _rows(rows):
    return {row["name"]: row for row in rows}


# ---- changes

def changes(data, rng):
    made = [(name, change(data, rng)) for name, change in CHANGES.items()]
    made = [(name, changed) for name, changed in made if changed is not None]
    return rng.sample(made, min(4, len(made)))


def _game(rng, a, b, winner, forfeit=False):
    if rng.random() < 0.5:
        a, b = b, a
    return {"a": a, "b": b, "winner": winner, "forfeit": forfeit}


def _everybody(rng, names, but=()):
    """Forfeited games, one won by each of `names` except those in `but`."""
    order = rng.sample(names, len(names))
    return [_game(rng, name, order[i - 1], name, True) for i, name in enumerate(order) if name not in but]


def _pair(game):
    return frozenset((game["a"], game["b"]))


def _new_name(rng, taken):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(2, 4)))
        if name not in taken:
            taken.append(name)
            return name


def _nothing(data, rng):
    """Changes of which none has an effect."""
    changed = copy.deepcopy(data)
    names = [player["name"] for player in data["players"]]
    rng.shuffle(changed["players"])
    for p, games in enumerate(changed["periods"]):
        present = sorted({name for game in games for name in
                          ([game["winner"]] if game["forfeit"] else [game["a"], game["b"]])})
        met = Counter(_pair(game) for game in games if not game["forfeit"])
        for pair in sorted((sorted(pair) for pair, n in met.items() if n >= data["pair_limit"])):
            if len(games) < MOST_GAMES and rng.random() < 0.7:
                games.append(_game(rng, *pair, rng.choice([*pair, None])))
        for _ in range(rng.randint(1, 3)):
            if present and len(games) < MOST_GAMES:
                winner = rng.choice(present)
                absent = [name for name in names if name not in present]
                loser = rng.choice(absent if absent and rng.random() < 0.6 else [n for n in names if n != winner])
                games.insert(0, _game(rng, winner, loser, winner, True))
        changed["periods"][p] = _mixed(games, rng)

    room = MOST_PERIODS - len(data["periods"])
    if len(names) > 1 and room and rng.random() < 0.6:
        breaks = rng.choice([0, min(data["grace"], room - 1)])
        first = _everybody(rng, names)
        unrated = [player["name"] for player in data["players"] if player["rating"] is None]
        if len(unrated) > 1:
            for _ in range(rng.randint(1, data["min_games"] + 1)):
                a, b = rng.sample(unrated, 2)
                first.append(_game(rng, a, b, rng.choice([a, b, None])))
        changed["periods"] = [[] for _ in range(breaks)] + [first] + changed["periods"]
        room -= breaks + 1
    if len(names) > 1 and room and rng.random() < 0.7:
        breaks = rng.choice([0, min(data["grace"], room - 1)])
        changed["periods"] += [_everybody(rng, names)] + [[] for _ in range(breaks)]
    return changed


def _mixed(games, rng):
    """The games in another order, with sides swapped, but those of the same two players still in their old order."""
    waiting = {}
    for game in games:
        waiting.setdefault(_pair(game), []).append(game)
    order = [_pair(game) for game in games]
    rng.shuffle(order)
    mixed = [waiting[pair].pop(0) for pair in order]
    return [_game(rng, game["a"], game["b"], game["winner"], game["forfeit"]) for game in mixed]


def _break(data, rng):
    """At the end a period in which all take part, `grace` periods without play and 1 to 3 more."""
    names = [player["name"] for player in data["players"]]
    room = MOST_PERIODS - len(data["periods"]) - 1 - data["grace"]
    if room < 1 or len(names) < 2:
        return None
    changed = copy.deepcopy(data)
    more = rng.randint(1, min(3, room))
    changed["periods"] += [_everybody(rng, names)] + [[] for _ in range(data["grace"] + more)]
    if rng.random() < 0.6:
        winner = rng.choice(names)
        changed["periods"][-1] = [_game(rng, winner, name, winner, True) for name in names if name != winner]
    return changed


def _shift(data, rng):
    """All ratings, peaks, top and floor moved by the same number."""
    values = [data["top"], data["floor"]]
    values += [player[key] for player in data["players"] for key in ("rating", "peak") if player[key] is not None]
    low, high = -min(values), 4000 - max(values)
    by = rng.choice([low, high, rng.randint(low, high), rng.randint(low, high)]) or high or low
    if not by:
        return None
    changed = copy.deepcopy(data)
    changed["top"] += by
    changed["floor"] += by
    for player in changed["players"]:
        if player["rating"] is not None:
            player["rating"] += by
            player["peak"] += by
    return changed


def _result(data, rng):
    """Another result for one game of the last period: the first that two players have there, so it is within pair_limit."""
    if not data["periods"]:
        return None
    before, seen, fitting = _rows(data["players"]), set(), []
    earlier = _earlier(data)
    for i, game in enumerate(data["periods"][-1]):
        if game["forfeit"] or _pair(game) in seen:
            continue
        seen.add(_pair(game))
        unrated = [name for name in (game["a"], game["b"]) if before[name]["rating"] is None]
        if not unrated or len(unrated) == 1 and earlier[unrated[0]] < data["min_games"]:
            fitting.append(i)
    if not fitting:
        return None
    changed = copy.deepcopy(data)
    game = changed["periods"][-1][rng.choice(fitting)]
    game["winner"] = rng.choice([winner for winner in (game["a"], game["b"], None) if winner != game["winner"]])
    return changed


def _earlier(data):
    """How many games that were not forfeited each player has before the last period."""
    return Counter(name for games in data["periods"][:-1] for game in games if not game["forfeit"]
                   for name in (game["a"], game["b"]))


def _last_period(data, rng):
    """One more period at the end. In it two players with a rating meet, newcomers play, and all others win by forfeit."""
    names = [player["name"] for player in data["players"]]
    rated = [player["name"] for player in data["players"] if player["rating"] is not None]
    if len(data["periods"]) == MOST_PERIODS or len(rated) < 2:
        return None
    changed, taken, last = copy.deepcopy(data), list(names), []
    pair = rng.sample(rated, 2)
    met = Counter(_pair(game) for games in data["periods"] for game in games if not game["forfeit"])
    often = sorted(sorted(p) for p in met if p <= set(rated))
    if often and rng.random() < 0.6:
        pair = max(often, key=lambda p: met[frozenset(p)])
        rng.shuffle(pair)
    results = [rng.choice([pair[0], pair[0], pair[0], None])] * rng.randint(1, min(3, data["pair_limit"]))
    last += [_game(rng, *pair, winner) for winner in results]
    busy = set(pair)

    if len(names) + 2 <= MOST_PLAYERS and rng.random() < 0.85:
        busy |= _add_newcomers(changed, last, rated, pair, taken, rng)
    if len(changed["players"]) + 2 <= MOST_PLAYERS and rng.random() < 0.5:
        _add_guests(changed, last, taken, rng)
    changed["periods"].append(_mixed(last + _everybody(rng, names, busy), rng))
    room = MOST_PERIODS - len(changed["periods"])
    if rng.random() < 0.4:
        changed["periods"] += [[] for _ in range(min(room, data["grace"], 2))]
    return changed


def _add_newcomers(changed, last, rated, pair, taken, rng):
    """A player without a rating who plays against players with one, and another who only plays against the first."""
    limit, least = changed["pair_limit"], changed["min_games"]
    one = _new_name(rng, taken)
    wanted = max(1, least + rng.choice([-1, 0, 0, 1, 2]))
    others = [pair[0]] if rng.random() < 0.5 else rng.sample(rated, min(len(rated), rng.randint(1, 3)))
    result = rng.choice(["win", "draw", "loss", "any"])

    def games(opponents, count):
        slots = (opponents * limit)[:count]
        return [_game(rng, one, other, {"win": one, "loss": other, "draw": None}.get(result, rng.choice([one, other, None])))
                for other in slots]

    early = rng.randint(0, min(least - 1, wanted - 1))
    names = [player["name"] for player in changed["players"]]
    if early and len(changed["periods"]) + 2 <= MOST_PERIODS and rng.random() < 0.5:
        first = games(others, early)
        changed["periods"].insert(0, _mixed(first + _everybody(rng, names), rng))
        wanted -= len(first)
    added = games(others, wanted)
    last += added
    changed["players"].insert(rng.randint(0, len(names)), {"name": one, "rating": None, "peak": None, "games": 0})
    if rng.random() < 0.5:
        two = _new_name(rng, taken)
        last.append(_game(rng, one, two, rng.choice([one, two, None])))
        changed["players"].append({"name": two, "rating": None, "peak": None, "games": 0})
    return {name for game in added for name in (game["a"], game["b"])}


def _add_guests(changed, last, taken, rng):
    """Two players with a rating who only draw with each other, with half a point at stake for each."""
    if any(len(games) + 2 > MOST_GAMES for games in changed["periods"]):
        return
    factor = 20 if changed["top"] > 100 and rng.random() < 0.6 else 10
    count = rng.choice([n for n in (1, 2, 5, 10) if n <= changed["pair_limit"] and 500 % (n * factor) == 0])
    apart = 500 // (count * factor)
    low = rng.randint(0, (changed["top"] - 1 if factor == 20 else 4000) - apart)
    one, two = _new_name(rng, taken), _new_name(rng, taken)
    for games in changed["periods"]:
        games += [_game(rng, one, two, one, True), _game(rng, one, two, two, True)]
    last += [_game(rng, one, two, None) for _ in range(count)]
    for name, rating in ((one, low), (two, low + apart)):
        changed["players"].append({"name": name, "rating": rating, "peak": rating if factor == 20 else 4000,
                                   "games": changed["new_until"] + rng.randint(0, 50)})


CHANGES = {"nothing": _nothing, "break": _break, "shift": _shift, "result": _result, "last period": _last_period}


# ---- comparisons

def compare(name, data, output, changed, changed_output):
    return COMPARISONS[name](data, _rows(output), changed, _rows(changed_output))


def _same(old, new, but=()):
    for name, row in old.items():
        if name not in but and new[name] != row:
            return f"{name}: the change must have no effect, but {row} became {new[name]}"
    return None


def _compare_nothing(data, old, changed, new):
    # Kind 3. No effect: the order of players (Input: no particular order), the sides of a game, the order of the games in
    # a period but for those of the same two players (all calculations use the ratings at its start); a forfeited game whose
    # winner takes part anyway (not rated, not played for the loser); a game beyond pair_limit; games between two players
    # without a rating; a period of forfeits won by everybody, before or after all others; up to `grace` periods without
    # play before or after such a period.
    return _same(old, new)


def _compare_break(data, old, changed, new):
    # Kind 3. Periods without play: after a period in which all take part and `grace` periods without play, each further one
    # costs `decay`, down to floor. The winner of a forfeited game takes part, its loser doesn't. Peak and games stay.
    more = len(changed["periods"]) - len(data["periods"]) - 1 - data["grace"]
    winners = {game["winner"] for game in changed["periods"][-1]}
    for name, row in old.items():
        want = dict(row)
        if row["rating"] is not None and row["rating"] > data["floor"]:
            want["rating"] = max(data["floor"], row["rating"] - data["decay"] * (more - (name in winners)))
        if new[name] != want:
            return f"{name}: after a longer break {row} became {new[name]}"
    return None


def _compare_shift(data, old, changed, new):
    # Kind 3. Only differences between ratings, peaks, top and floor matter, so moving all of them moves the answer.
    by = changed["top"] - data["top"]
    moved = {name: row if row["rating"] is None else row | {"rating": row["rating"] + by, "peak": row["peak"] + by}
             for name, row in old.items()}
    return _same(moved, new)


def _compare_result(data, old, changed, new):
    game, now = next((a, b) for a, b in zip(data["periods"][-1], changed["periods"][-1]) if a != b)
    before, earlier = _rows(data["players"]), _earlier(data)
    pair = (game["a"], game["b"])
    # Kind 3. All calculations use the ratings at the start of the period, so a result in the last one matters to its two
    # players only; and it doesn't matter to the games of anybody.
    if problem := _same(old, new, pair):
        return problem
    if any(new[name]["games"] != old[name]["games"] for name in pair):
        return "another result changed the number of games"

    unrated = [name for name in pair if before[name]["rating"] is None]
    for name in pair:
        steps = _score(now, name) - _score(game, name)
        was, row = old[name], new[name]
        if unrated and name not in unrated:
            # Kind 3. Rated games against an opponent without a rating don't change a player's rating.
            if row != was:
                return f"{name}: the result against a player without a rating changed {was} to {row}"
        elif unrated:
            # Kind 3. Players without a rating: a win is worth 400 more than a draw, a draw 400 more than a loss. The total
            # moves by that, and the average by its share, but for the rounding.
            if was["rating"] is None or row["rating"] is None:
                if row != was:
                    return f"{name}: another result changed {was} to {row}"
            elif abs((row["rating"] - was["rating"]) * row["games"] - 400 * steps) >= row["games"]:
                return f"{name}: another result moved the first rating from {was['rating']} to {row['rating']}"
        else:
            # Kind 3. Players with a rating: a win scores 500 more than a draw, a draw 500 more than a loss, times the factor.
            # That is a whole number of points; a half rounded away from zero on both sides of zero can add one.
            moved = abs(row["rating"] - was["rating"])
            if (row["rating"] > was["rating"]) != (steps > 0):
                return f"{name}: a better result lowered the rating, or a worse one raised it"
            exact = [factor * abs(steps) // 2 for factor in _factors(data, before[name], was, earlier[name])]
            if not any(moved in (points, points + 1) for points in exact):
                return f"{name}: another result moved the rating by {moved}"
            # Kind 3. Peak: raised if the new rating is higher.
            if steps > 0 and row["peak"] != max(was["peak"], row["rating"]):
                return f"{name}: a better result changed the peak from {was['peak']} to {row['peak']}"
            if steps < 0 and (row["peak"] > was["peak"] or was["peak"] > was["rating"] and row["peak"] != was["peak"]):
                return f"{name}: a worse result changed the peak from {was['peak']} to {row['peak']}"
    return None


def _score(game, name):
    return 1 if game["winner"] is None else 2 if game["winner"] == name else 0


def _factors(data, before, after, earlier):
    """The factors the player can have in the last period: a peak and a number of games never go down."""
    if not earlier:
        after = before
    if before["peak"] >= data["top"]:
        return [10]
    found = [10] if after["peak"] >= data["top"] else []
    if before["games"] < data["new_until"]:
        found.append(40)
    if after["games"] >= data["new_until"]:
        found.append(20)
    return found


def _compare_last_period(data, old, changed, new):
    start = _rows(changed["players"])
    extra = [name for name in start if name not in old]
    place = _place_of_last(data, changed)
    last = [game for game in changed["periods"][place] if not game["forfeit"]]
    pair = next((game["a"], game["b"]) for game in last if game["a"] in old and game["b"] in old)
    # Kind 3. Forfeited games and games against a player without a rating change neither rating nor games, and those who
    # won or played them took part. So only the two who met change.
    if problem := _same(old, new, pair):
        return problem
    if problem := _compare_pair(data, old, new, pair, [game for game in last if set(pair) == _pair(game)]):
        return problem

    guests = sorted((name for name in extra if start[name]["rating"] is not None), key=lambda name: start[name]["rating"])
    if guests:
        # Kind 3. Players with a rating: the added draws put half a point at stake, which is rounded once and away from
        # zero, up for the lower and down for the higher. Both add the games.
        count = sum(set(guests) == _pair(game) for game in last)
        for name, by in zip(guests, (1, -1)):
            if new[name]["rating"] != start[name]["rating"] + by or new[name]["games"] != start[name]["games"] + count:
                return f"{name}: half a point turned {start[name]} into {new[name]}"

    for name in extra:
        if start[name]["rating"] is None:
            if problem := _compare_newcomer(data, old, changed, new[name], place):
                return problem
    return None


def _place_of_last(data, changed):
    """Where the added last period is; after it there may be periods without play, and one may be added before all others."""
    return max(p for p, games in enumerate(changed["periods"]) if games and p >= len(data["periods"]))


def _compare_pair(data, old, new, pair, games):
    moved, factors = [], []
    for name in pair:
        was, row = old[name], new[name]
        # Kind 3. Players with a rating: the added rated games are added to `games`, those against newcomers are not.
        if row["games"] != was["games"] + len(games):
            return f"{name}: {len(games)} more rated games turned {was['games']} into {row['games']}"
        # Kind 3. Peak: raised if the new rating is higher.
        if row["peak"] != max(was["peak"], row["rating"]):
            return f"{name}: the peak went from {was['peak']} to {row['peak']} at rating {row['rating']}"
        moved.append(row["rating"] - was["rating"])
        factors.append(10 if was["peak"] >= data["top"] else 40 if was["games"] < data["new_until"] else 20)
        # Kind 1. A difference counts as at most 400, so a win is 100 to 900 points above the expected score, a loss as many
        # below it, and a draw at most 400 away from it.
        sign = {0: -1, 1: 0, 2: 1}[_score(games[0], name)]
        low, high = (100, 900) if sign else (-400, 400)
        points = moved[-1] * (sign or 1) * 1000
        if not low * factors[-1] * len(games) <= points <= high * factors[-1] * len(games):
            return f"{name}: {len(games)} equal results moved the rating by {moved[-1]}"
    # Kind 2. What one scores above the expected score, the other scores below it, each times the own factor and rounded.
    if 2 * abs(moved[0] * factors[1] + moved[1] * factors[0]) > sum(factors):
        return f"the ratings of {pair[0]} and {pair[1]} moved by {moved[0]} and {moved[1]}"
    # Kind 1. A draw is no gain for the higher rating and no loss for the lower one.
    if games[0]["winner"] is None:
        apart = old[pair[0]]["rating"] - old[pair[1]]["rating"]
        if moved[0] * apart > 0 or moved[1] * apart < 0 or not apart and any(moved):
            return f"draws moved {pair[0]} and {pair[1]} the wrong way"
    return None


def _compare_newcomer(data, old, changed, row, place):
    # The games against players of the first input, with the ratings those had at the start of the period: before all
    # periods the input's, after them the first output's.
    worth = []
    added = [(place, old)]
    if place > len(data["periods"]):
        added.append((0, _rows(data["players"])))
    for p, ratings in added:
        for game in changed["periods"][p]:
            if row["name"] in _pair(game) and not game["forfeit"]:
                (other,) = _pair(game) - {row["name"]}
                if other in ratings:
                    worth.append(ratings[other]["rating"] + 400 * (_score(game, row["name"]) - 1))
    # Kind 3. Players without a rating: all their added rated games are collected, those against another player without a
    # rating are not, and they become the player's games.
    if row["games"] != len(worth):
        return f"{row['name']}: has {row['games']} games after {len(worth)} rated ones"
    if row["rating"] is None:
        return None
    # Kind 3. The first peak is the first rating, and up to `grace` periods without play don't change either.
    if row["peak"] != row["rating"]:
        return f"{row['name']}: the first peak is not the first rating"
    # Kind 1. An average rounded down is not above the average, and not below the smallest value.
    if row["rating"] < min(worth) or row["rating"] * len(worth) > sum(worth):
        return f"{row['name']}: a first rating of {row['rating']} from games worth {worth}"
    return None


COMPARISONS = {"nothing": _compare_nothing, "break": _compare_break, "shift": _compare_shift, "result": _compare_result,
               "last period": _compare_last_period}
