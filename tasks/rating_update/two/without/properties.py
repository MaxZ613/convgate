"""Properties of the rating update. Kinds: 1 plain fact or bound, 2 conserved total, 3 effect of a known change."""
from collections import Counter

KEYS = {"name", "rating", "peak", "games"}


# ---------------------------------------------------------------- facts about the input

def _pair(game):
    return frozenset((game["a"], game["b"]))


def _present(period):
    """Forfeited games count as played for their winner only."""
    found = set()
    for game in period:
        found |= {game["winner"]} if game["forfeit"] else {game["a"], game["b"]}
    return found


def _within_limit(period, limit):
    """Places of the games that are not forfeited and among the first `limit` of their pair."""
    seen, places = Counter(), []
    for i, game in enumerate(period):
        if not game["forfeit"]:
            seen[_pair(game)] += 1
            if seen[_pair(game)] <= limit:
                places.append(i)
    return places


def _surely_unrated(data, number):
    """Players without a rating who have played too few games before period `number` to have one by then."""
    played = Counter(name for period in data["periods"][:number] for game in period if not game["forfeit"]
                     for name in _pair(game))
    return {p["name"] for p in data["players"] if p["rating"] is None and played[p["name"]] < data["min_games"]}


def _factor(data, peak, games):
    return 10 if peak >= data["top"] else 40 if games < data["new_until"] else 20


def _last_factors(data, before, after):
    """The factors a player can have had in the last period: neither peak nor games ever fall."""
    if len(data["periods"]) == 1:
        return {_factor(data, before["peak"], before["games"])}
    return {_factor(data, peak, games) for peak in (before["peak"], after["peak"])
            for games in (before["games"], after["games"])}


def _by_name(rows):
    return {row["name"]: row for row in rows}


# ---------------------------------------------------------------- the output alone, or against its input

def check(data, output):
    return next(_wrong(data, output), None)


def _wrong(data, output):
    before = _by_name(data["players"])
    # Kind 1. "A list with one entry per player", "exactly the keys shown", "Numbers are integers".
    if type(output) is not list or len(output) != len(before):
        yield "not a list with one entry per player"
        return
    for row in output:
        if type(row) is not dict or set(row) != KEYS or type(row["name"]) is not str:
            yield "an entry is not an object with the right keys and a name"
            return
        if type(row["games"]) is not int or any(row[k] is not None and type(row[k]) is not int for k in ("rating", "peak")):
            yield "a number is not an integer"
            return
        if (row["rating"] is None) != (row["peak"] is None):
            yield "only one of rating and peak is null"
            return
    if {row["name"] for row in output} != set(before):
        yield "the names are not those of the players"
        return

    # Kind 1. Order: rating, highest first; then games, fewest first; then name; players without a rating last, by name.
    order = [(1, 0, 0, r["name"]) if r["rating"] is None else (0, -r["rating"], r["games"], r["name"]) for r in output]
    if order != sorted(order):
        yield "the players are not in the right order"

    after = _by_name(output)
    most, played = Counter(), Counter()
    for period in data["periods"]:
        for i in _within_limit(period, data["pair_limit"]):
            for name in _pair(period[i]):
                played[name] += 1
                (other,) = _pair(period[i]) - {name}
                most[name] += after[other]["rating"] is not None
    for name, old in before.items():
        new = after[name]
        # Kind 1. `games` only grows, by at most the games that are not forfeited, `pair_limit` per opponent and period,
        # and not by games against somebody who never has a rating.
        if not old["games"] <= new["games"] <= old["games"] + most[name]:
            yield f"{name}: games fell, or grew by more than the games played"
        # Kind 1. A rating is never lost; without one, fewer than `min_games` games are collected; a first one needs them.
        if new["rating"] is None:
            if old["rating"] is not None:
                yield f"{name}: lost the rating"
            elif new["games"] >= data["min_games"]:
                yield f"{name}: has no rating in spite of enough games"
            continue
        if old["rating"] is None and new["games"] < data["min_games"]:
            yield f"{name}: has a rating with too few games"
        # Kind 1. The peak is the highest rating so far.
        if new["peak"] < new["rating"] or (old["peak"] is not None and new["peak"] < old["peak"]):
            yield f"{name}: the peak is below a rating the player had"
        # Kind 1. A game moves a rating by at most 900 points times 40 / 1000, a period without play by at most `decay`.
        if old["rating"] is not None:
            reach = 36 * played[name]
            idle = max(0, len(data["periods"]) - data["grace"]) * data["decay"]
            if not old["rating"] - reach - idle <= new["rating"] <= old["rating"] + reach:
                yield f"{name}: the rating moved too far"
            elif new["peak"] > max(old["peak"], old["rating"] + reach):
                yield f"{name}: the peak rose too far"

    # Kind 2. A rated game between players with a rating is added to the `games` of both.
    if all(old["rating"] is not None for old in before.values()):
        if sum(after[name]["games"] - before[name]["games"] for name in before) % 2:
            yield "the games added are an odd number in total"
    yield from _points_conserved(data, before, after)


def _points_conserved(data, before, after):
    # Kind 2. The scores minus the expected scores of a game add up to 0 over its two players, so the rating changes divided
    # by the factors add up to 0, but for one rounding per player and period. Only where factors stay the same, nobody
    # loses points for not playing and no first rating is used.
    periods = data["periods"]
    if not periods:
        return
    late = _surely_unrated(data, len(periods) - 1)
    here = [_present(period) for period in periods]
    total = slack = 0
    for name, old in before.items():
        new = after[name]
        if old["rating"] is None:
            if new["rating"] is not None and name not in late:
                return
            continue
        factors = _last_factors(data, old, new)
        absent = sum(name not in names for names in here)
        if len(factors) > 1 or (data["decay"] and absent > data["grace"]):
            return
        weight = 40 // factors.pop()
        total += weight * (new["rating"] - old["rating"])
        slack += weight * (len(periods) - absent)
    if 2 * abs(total) > slack:
        yield "the points won and lost do not add up"


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    found = []
    others = [("no effect", _no_effect), ("results", _results), ("meeting", _meeting), ("break", _break)]
    if changed := _between(data, rng):
        found.append(("between", changed))
        rng.shuffle(others)
    if len(data["periods"]) == 1:
        found = [(name, make(data, rng)) for name, make in (("raise", _raise), ("mirror", _mirror))]
        found = [(name, changed) for name, changed in found if changed]
        rng.shuffle(others)
    for name, make in others:
        if len(found) < 4 and (changed := make(data, rng)):
            found.append((name, changed))
    return found


def compare(name, data, output, changed, changed_output):
    judge = {"no effect": _same, "results": _results_moved, "meeting": _met, "break": _rested, "raise": _raised,
             "mirror": _mirrored, "between": _kept}[name]
    return next(judge(data, _by_name(output), changed, _by_name(changed_output)), None)


def _copy(data):
    return data | {"players": [dict(player) for player in data["players"]],
                   "periods": [[dict(game) for game in period] for period in data["periods"]]}


def _new_game(rng, a, b, winner, forfeit=False):
    if rng.random() < 0.5:
        a, b = b, a
    return {"a": a, "b": b, "winner": winner, "forfeit": forfeit}


def _rounding_allows(old, new, step, unit):
    """Whether a change can go from `old` to `new` if the unrounded one moves by step / unit; halves go away from zero."""
    low, rest = divmod(step, unit)
    if rest:
        return low <= new - old <= low + 1
    if old * new < 0:
        return new - old in ((low, low + 1) if low > 0 else (low - 1, low))
    return new - old == low


def _no_effect(data, rng):
    changed = _copy(data)
    names = [player["name"] for player in data["players"]]
    rated = [player["name"] for player in data["players"] if player["rating"] is not None]
    last = len(data["periods"]) - 1
    guest = None
    if len(names) < 40 and data["periods"]:
        guest = next(name for name in ("guest", *("guest" + chr(97 + i) for i in range(26)),
                                       *("guesta" + chr(97 + i) for i in range(26))) if name not in names)
    for number, period in enumerate(changed["periods"]):
        room = 100 - len(period)
        here = sorted(_present(period))
        places = set(_within_limit(period, data["pair_limit"]))
        met = Counter(_pair(game) for game in period if not game["forfeit"])
        for i, game in enumerate(period):
            if not game["forfeit"] and i not in places:
                game["winner"] = rng.choice([game["a"], game["b"], None])
            if rng.random() < 0.5:
                game["a"], game["b"] = game["b"], game["a"]
        extra = []
        for pair in sorted(sorted(pair) for pair, times in met.items() if times >= data["pair_limit"]):
            if rng.random() < 0.6:
                extra.append(_new_game(rng, *pair, rng.choice(pair)))
        unrated = sorted(_surely_unrated(data, number))
        if len(unrated) >= 2 and rng.random() < 0.7:
            a, b = rng.sample(unrated, 2)
            extra.append(_new_game(rng, a, b, rng.choice([a, b, None])))
        if guest and number == last:
            hosts = [name for name in here if name in rated]
            for host in rng.sample(hosts, min(len(hosts), 3)):
                extra.append(_new_game(rng, guest, host, rng.choice([guest, host, None])))
        if here and len(names) > 1:
            for _ in range(rng.randint(1, 4)):
                winner = rng.choice(here)
                loser = rng.choice([name for name in names if name != winner])
                extra.append(_new_game(rng, winner, loser, winner, True))
        rng.shuffle(extra)
        period += extra[:room]
        # a new order that keeps the order of the games of each pair; forfeited games go anywhere
        waiting = {}
        for game in period:
            waiting.setdefault((*sorted(_pair(game)), game["forfeit"]), []).append(game)
        slots = [(*sorted(_pair(game)), game["forfeit"]) for game in period]
        rng.shuffle(slots)
        queues = {key: iter(games) for key, games in waiting.items()}
        period[:] = [next(queues[key]) for key in slots]
    if guest:
        changed["players"].append({"name": guest, "rating": None, "peak": None, "games": 0})
    numbers = [data["top"], data["floor"]]
    numbers += [player[key] for player in data["players"] if player["rating"] is not None for key in ("rating", "peak")]
    shift = rng.randint(-min(numbers), 4000 - max(numbers))
    changed["top"] += shift
    changed["floor"] += shift
    for player in changed["players"]:
        if player["rating"] is not None:
            player["rating"] += shift
            player["peak"] += shift
    rng.shuffle(changed["players"])
    return changed


def _same(data, old, changed, new):
    # Kind 3. Without effect: the order of `players`; which player is `a`; the order of games but for those of one pair;
    # games after the first `pair_limit` of a pair; games between two players without a rating; a forfeited game for its
    # loser, and for a winner who plays anyway; games against somebody without a rating, for a rated player who plays anyway.
    # A shift of all ratings, peaks, `top` and `floor` shifts ratings and peaks by as much.
    shift = changed["top"] - data["top"]
    for name, row in old.items():
        want = row if row["rating"] is None else row | {"rating": row["rating"] + shift, "peak": row["peak"] + shift}
        if new[name] != want:
            yield f"{name}: changed by something that must have no effect"
    # Kind 3. The added player without a rating collects each game against a rated player, once per opponent here.
    for name in set(new) - set(old):
        added = sum(name in _pair(game) for game in changed["periods"][-1])
        if new[name]["games"] != added:
            yield f"{name}: did not collect the {added} added games"


def _certain(data):
    """(players with a rating, players surely without one) at the start of the last period."""
    return ({p["name"] for p in data["players"] if p["rating"] is not None},
            _surely_unrated(data, len(data["periods"]) - 1))


def _results(data, rng):
    if not data["periods"]:
        return None
    rated, unrated = _certain(data)
    period = data["periods"][-1]
    places = [i for i in _within_limit(period, data["pair_limit"])
              if _pair(period[i]) <= rated | unrated and _pair(period[i]) & rated]
    if not places:
        return None
    changed = _copy(data)
    for i in rng.sample(places, rng.randint(1, min(4, len(places)))):
        game = changed["periods"][-1][i]
        game["winner"] = rng.choice([w for w in (game["a"], game["b"], None) if w != game["winner"]])
    return changed


def _results_moved(data, old, changed, new):
    # Kind 3. Other results in rated games of the last period. A win is worth 1000 points, a draw 500 and a loss 0, so half
    # a point more moves the rating by half the factor. For a player without a rating a win is worth 400 more than a draw and
    # a draw 400 more than a loss, shared over the games collected. Nothing else changes.
    rated, _ = _certain(data)
    before = _by_name(data["players"])
    steps = Counter()
    for one, two in zip(data["periods"][-1], changed["periods"][-1]):
        for name in _pair(one):
            (other,) = _pair(one) - {name}
            if name in rated and other not in rated:
                continue
            for game, sign in ((one, -1), (two, 1)):
                steps[name] += sign * (1 if game["winner"] is None else 2 if game["winner"] == name else 0)
    for name, row in old.items():
        got, step = new[name], steps[name]
        if not step or row["rating"] is None:
            if got != row:
                yield f"{name}: changed by results that don't count for this player"
            continue
        if got["rating"] is None or got["games"] != row["games"]:
            yield f"{name}: the number of games depends on the results"
            continue
        rise = got["rating"] - row["rating"]
        if name not in rated:
            if not _rounding_allows(0, rise, 400 * step, row["games"]):
                yield f"{name}: the first rating does not follow the results"
            elif got["peak"] - row["peak"] != rise:
                yield f"{name}: the first peak does not follow the first rating"
            continue
        possible = [factor * step // 2 for factor in _last_factors(data, before[name], row)]
        if len(data["periods"]) == 1:
            start = before[name]["rating"]
            fits = _rounding_allows(row["rating"] - start, got["rating"] - start, possible[0], 1)
        else:
            fits = any(rise in ((move, move + 1) if move > 0 else (move - 1, move)) for move in possible)
        if not fits:
            yield f"{name}: the rating does not follow the results"
        elif not min(0, rise) <= got["peak"] - row["peak"] <= max(0, rise):
            yield f"{name}: the peak moved more than the rating"


def _between(data, rng):
    if not 2 <= len(data["periods"]) <= 23:
        return None
    rated, unrated = _certain(data)
    *earlier, last = data["periods"]
    here = _present(last)
    collecting = unrated & {name for game in last if not game["forfeit"] for name in _pair(game)}
    away = rated - here
    met = {name for period in earlier for game in period if not game["forfeit"] and _pair(game) & collecting
           for name in _pair(game)} & away
    if not met or len(away) < 2:
        return None
    names = [player["name"] for player in data["players"]]
    rng.shuffle(names)
    period = [_new_game(rng, a, b, a, True) for a, b in zip(names, names[1:] + names[:1])]
    one = rng.choice(sorted(met))
    two = rng.choice(sorted(away - {one}))
    winner = rng.choice([one, two])
    period += [_new_game(rng, one, two, winner) for _ in range(data["pair_limit"])]
    changed = _copy(data)
    changed["periods"].insert(-1, period)
    return changed


def _kept(data, old, changed, new):
    # Kind 3. A period added before the last one, in which everybody wins by forfeit and two rated players who are away in the
    # last period play each other. A collected game is worth the opponent's rating at the start of its own period, so
    # nothing changes for those who take part in the last period and for players without a rating.
    here = _present(data["periods"][-1])
    for name, row in old.items():
        if (name in here or row["rating"] is None) and new[name] != row:
            yield f"{name}: changed by games of others that must have no effect"


def _meeting(data, rng):
    if len(data["periods"]) >= 24 or len(data["players"]) < 2:
        return None
    names = [player["name"] for player in data["players"]]
    rng.shuffle(names)
    pairs = list(zip(names[::2], names[1::2]))
    limit = data["pair_limit"]
    period = []
    for a, b in pairs:
        results = [rng.choice([a, a, b, None]) for _ in range(limit)] + [b]
        times = min(rng.choice([1, limit, limit + 1, limit + 1]), 100 // len(pairs))
        period += [_new_game(rng, a, b, winner) for winner in results[:times]]
    changed = _copy(data)
    changed["periods"].append(period)
    return changed


def _met(data, old, changed, new):
    period = changed["periods"][-1]
    places = _within_limit(period, data["pair_limit"])
    pairs = {}
    for i in places:
        pairs.setdefault(tuple(sorted(_pair(period[i]))), []).append(period[i]["winner"])
    for name in set(old) - {name for pair in pairs for name in pair}:
        # Kind 3. One more period without play costs at most `decay` points and nothing else.
        row, got = old[name], new[name]
        if got | {"rating": None} != row | {"rating": None}:
            yield f"{name}: peak or games changed without play"
        elif row["rating"] is not None and not row["rating"] - data["decay"] <= got["rating"] <= row["rating"]:
            yield f"{name}: a period without play cost more than decay"
    for (a, b), winners in pairs.items():
        rated = [name for name in (a, b) if old[name]["rating"] is not None]
        if not rated:
            # Kind 3. An added game in which both players have no rating is not rated.
            if new[a] != old[a] or new[b] != old[b]:
                yield f"{a}, {b}: changed by games without a rated player"
            continue
        if len(rated) == 1:
            # Kind 3. Added games against an opponent without a rating leave a rated player as before; the opponent
            # collects them.
            (other,) = {a, b} - set(rated)
            if new[rated[0]] != old[rated[0]]:
                yield f"{rated[0]}: changed by games against a player without a rating"
            if new[other]["games"] != old[other]["games"] + len(winners):
                yield f"{other}: did not collect the added games"
            continue
        # Kind 3. The first `pair_limit` added games of a pair with ratings are added to the `games` of both.
        if any(new[name]["games"] != old[name]["games"] + len(winners) for name in (a, b)):
            yield f"{a}, {b}: the added games are not all counted, or too many are"
            continue
        moves = [new[name]["rating"] - old[name]["rating"] for name in (a, b)]
        factors = [_factor(data, old[name]["peak"], old[name]["games"]) for name in (a, b)]
        # Kind 2. What one wins in the added games the other loses, each times the own factor and rounded once; with equal
        # factors exactly.
        off = abs(moves[0] * factors[1] + moves[1] * factors[0])
        if off if factors[0] == factors[1] else 2 * off > sum(factors):
            yield f"{a}, {b}: the points won and lost do not add up"
        # Kind 1. The expected score of a game is from 100 to 900 points, and not below 500 for the higher rating.
        for name, other, move, factor in ((a, b, moves[0], factors[0]), (b, a, moves[1], factors[1])):
            score = sum(500 if winner is None else 1000 if winner == name else 0 for winner in winners)
            gap = old[name]["rating"] - old[other]["rating"]
            most = score - (500 if gap > 0 else 100) * len(winners)
            least = score - (500 if gap < 0 else 900) * len(winners)
            if not least * factor - 500 <= 1000 * move <= most * factor + 500:
                yield f"{name}: the rating change does not fit the added results"


def _break(data, rng):
    names = [player["name"] for player in data["players"]]
    room = 24 - len(data["periods"]) - data["grace"]
    if room < 1:
        return None
    changed = _copy(data)
    if room > 1 and len(names) > 1 and rng.random() < 0.6:
        rng.shuffle(names)
        changed["periods"].append([_new_game(rng, a, b, a, True) for a, b in zip(names, names[1:] + names[:1])])
        room -= 1
    winner = rng.choice(names) if len(names) > 1 and rng.random() < 0.6 else None
    losers = [name for name in names if name != winner]
    for _ in range(data["grace"] + min(room, rng.choice([1, 2, 2, 3]))):
        beaten = rng.sample(losers, rng.randint(1, min(4, len(losers)))) if winner else []
        changed["periods"].append([_new_game(rng, winner, loser, winner, True) for loser in beaten])
    return changed


def _rested(data, old, changed, new):
    # Kind 3. Added periods in which nobody plays, but for one player who wins by forfeit. Whoever took part just before
    # loses `decay` points in each of them after the first `grace`, down to `floor`; the others lose that at least, and
    # `decay` in each at most. Whoever wins by forfeit takes part and loses nothing. Peaks and games stay.
    added = changed["periods"][len(data["periods"]):]
    names = set(old)
    fresh = _present(data["periods"][-1]) if data["periods"] else names
    if len(names) > 1 and _present(added[0]) == names:
        fresh, added = names, added[1:]
    winners = _present(added[0]) if added else set()
    costly = len(added) - data["grace"]
    for name, row in old.items():
        got = new[name]
        if row["rating"] is None or name in winners:
            if got != row:
                yield f"{name}: changed in periods that must have no effect"
            continue
        if got | {"rating": None} != row | {"rating": None}:
            yield f"{name}: peak or games changed without play"
            continue
        most_lost = max(0, row["rating"] - data["floor"])
        loss = row["rating"] - got["rating"]
        least = min(most_lost, costly * data["decay"])
        most = least if name in fresh else min(most_lost, len(added) * data["decay"])
        if not least <= loss <= most:
            yield f"{name}: the loss of {loss} does not fit the added periods without play"


def _rated_pairs(data):
    """How often each two players meet in the only period, within the limit: {name: {other: times}}."""
    met = {player["name"]: Counter() for player in data["players"]}
    period = data["periods"][0]
    for i in _within_limit(period, data["pair_limit"]):
        a, b = period[i]["a"], period[i]["b"]
        met[a][b] += 1
        met[b][a] += 1
    return met


def _raise(data, rng):
    players = _by_name(data["players"])
    met = _rated_pairs(data)
    movable = [name for name, others in met.items() if others and players[name]["rating"] is not None]
    rng.shuffle(movable)
    for name in movable:
        player = players[name]
        steps = [sign * 25 * size for size in range(1, 21) for sign in (1, -1)] + [rng.randint(-300, 300) or 7]
        rng.shuffle(steps)
        gaps = [player["rating"] - players[other]["rating"] for other in met[name] if players[other]["rating"] is not None]
        for step in steps:
            rating = player["rating"] + step
            if not 0 <= rating <= 4000 or (player["peak"] < data["top"] <= rating):
                continue
            if all(_responds(gap, step) is not None for gap in gaps):
                changed = _copy(data)
                for row in changed["players"]:
                    if row["name"] == name:
                        row["rating"], row["peak"] = rating, max(row["peak"], rating)
                return changed
    return None


def _responds(gap, step):
    """1 if a rating difference stays within 400, 0 if it stays outside on the same side, else None."""
    if abs(gap) <= 400 and abs(gap + step) <= 400:
        return 1
    if min(gap, gap + step) >= 400 or max(gap, gap + step) <= -400:
        return 0
    return None


def _raised(data, old, changed, new):
    # Kind 3. One player starts with another rating. The expected score of each game moves by as many points, up for this
    # player and down for the opponent, and not at all where the difference counts as 400 before and after. A game against
    # this player is worth as much more to an opponent without a rating. Nothing else changes.
    before, start = _by_name(data["players"]), _by_name(changed["players"])
    (moved,) = [name for name in before if before[name]["rating"] != start[name]["rating"]]
    step = start[moved]["rating"] - before[moved]["rating"]
    meetings = _rated_pairs(data)[moved]
    shifts = Counter()
    for other, times in meetings.items():
        if before[other]["rating"] is not None:
            by = step * times * _responds(before[moved]["rating"] - before[other]["rating"], step)
            shifts[moved] -= by
            shifts[other] += by
    for name, row in old.items():
        got = new[name]
        if got["games"] != row["games"]:
            yield f"{name}: the number of games depends on a rating"
        elif before[name]["rating"] is None:
            if name not in meetings or row["rating"] is None:
                if got != row:
                    yield f"{name}: changed by the rating of somebody else"
            elif got["rating"] is None or not _rounding_allows(
                    0, got["rating"] - row["rating"], step * meetings[name], row["games"]):
                yield f"{name}: the first rating does not follow the opponent's rating"
        elif name != moved and name not in meetings:
            if got != row:
                yield f"{name}: changed by the rating of somebody else"
        else:
            factor = _factor(data, before[name]["peak"], before[name]["games"])
            if not _rounding_allows(row["rating"] - before[name]["rating"], got["rating"] - start[name]["rating"],
                                    factor * shifts[name], 1000):
                yield f"{name}: the rating change does not follow the rating difference"


def _mirror(data, rng):
    ratings = [player["rating"] for player in data["players"] if player["rating"] is not None]
    if not ratings:
        return None
    ends = min(ratings) + max(ratings)
    changed = _copy(data)
    players = _by_name(changed["players"])
    is_top = {name: p["rating"] is not None and p["peak"] >= data["top"] for name, p in players.items()}
    for player in players.values():
        if player["rating"] is not None:
            player["rating"] = ends - player["rating"]
    # one opponent of a player without a rating gets one point less
    met = _rated_pairs(data)
    unrated = [name for name, others in met.items() if players[name]["rating"] is None
               and sum(times for other, times in others.items() if players[other]["rating"] is not None) >= data["min_games"]]
    if unrated:
        once = [other for other, times in met[rng.choice(unrated)].items() if times == 1 and players[other]["rating"]]
        if once:
            players[min(once, key=lambda other: (len(met[other]), other))]["rating"] -= 1
    highest = max((p["rating"] for name, p in players.items() if p["rating"] is not None and not is_top[name]), default=-1)
    if highest >= 4000:
        return None
    if highest >= data["top"]:
        changed["top"] = 4000
    for name, player in players.items():
        if player["rating"] is not None:
            player["peak"] = max(player["rating"], changed["top"]) if is_top[name] else player["rating"]
    for game in changed["periods"][0]:
        if game["winner"] is not None and not game["forfeit"]:
            game["winner"] = game["b"] if game["winner"] == game["a"] else game["a"]
    return changed


def _mirrored(data, old, changed, new):
    # Kind 3. All results and all rating differences turned round, with the same factors: each rating change turns round
    # too, as halves are rounded away from zero on both sides. The worth of a collected game turns round as well, but
    # the average is rounded down on both sides, so the two first ratings add up to one less than without rounding, or to the
    # same if nothing was rounded; with one point less in the total, always to one less.
    before, start = _by_name(data["players"]), _by_name(changed["players"])
    ratings = [player["rating"] for player in before.values() if player["rating"] is not None]
    ends = min(ratings) + max(ratings)
    met = _rated_pairs(data)
    lowered = {name for name, p in before.items() if p["rating"] is not None and p["rating"] + start[name]["rating"] != ends}
    here = _present(data["periods"][0])
    for name, row in old.items():
        got = new[name]
        if got["games"] != row["games"] or (got["rating"] is None) != (row["rating"] is None):
            yield f"{name}: the number of games depends on the results"
        elif before[name]["rating"] is not None:
            if name in here and name not in lowered and not lowered & set(met[name]):
                if row["rating"] - before[name]["rating"] != start[name]["rating"] - got["rating"]:
                    yield f"{name}: the rating change does not turn round with the results"
        elif row["rating"] is not None:
            less = sum(met[name][other] for other in lowered)
            total = row["rating"] + got["rating"] - ends
            if less <= 1 and total not in ((-1,) if less else (-1, 0)):
                yield f"{name}: the first rating is not rounded down"
