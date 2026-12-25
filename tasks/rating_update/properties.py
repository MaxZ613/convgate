"""What must hold for any right answer to rating_update, without knowing the answer."""
from collections import Counter

KEYS = {"name", "rating", "peak", "games"}
FRESH = "zq"  # the names of added players begin with this


def _played(games):
    """Who takes part in a period, as the spec states it: everybody but the losers of forfeited games."""
    return {name for game in games for name in ([game["winner"]] if game["forfeit"] else [game["a"], game["b"]])}


def check(data, output):
    # Kind 1 (shape): one entry per player, with the keys and types of the spec.
    if type(output) is not list or len(output) != len(data["players"]):
        return "not one entry per player"
    for i, row in enumerate(output):
        if type(row) is not dict or row.keys() != KEYS or type(row["name"]) is not str or type(row["games"]) is not int:
            return f"entry {i}: wrong keys or types"
        if type(row["rating"]) is not type(row["peak"]) or not (row["rating"] is None or type(row["rating"]) is int):
            return f"entry {i}: rating and peak must both be integers or both null"
    before = {player["name"]: player for player in data["players"]}
    # Kind 1 (names).
    if {row["name"] for row in output} != before.keys():
        return "not the names of the players"
    # Kind 1 (order): rated first, highest first, then fewest games, then by name; the unrated by name.
    order = [(1, 0, 0, row["name"]) if row["rating"] is None else (0, -row["rating"], row["games"], row["name"])
             for row in output]
    if order != sorted(order):
        return "wrong order"

    rated_at_last = {row["name"] for row in output if row["rating"] is not None}
    met, seen = Counter(), Counter()
    for games in data["periods"]:
        for game in games:
            seen.update((game["a"], game["b"]))
            if not game["forfeit"]:
                met.update((name, other in rated_at_last) for name, other in ((game["a"], game["b"]), (game["b"], game["a"])))
    periods = len(data["periods"])
    for row in output:
        name, old = row["name"], before[row["name"]]
        added = row["games"] - old["games"]
        # Kind 1 (bounds): only games that are not forfeited count, and only against an opponent who has a rating, which nobody
        # loses again.
        if not 0 <= added <= met[name, True]:
            return f"{name}: {added} games added, which is too few or too many"
        if old["rating"] is None:
            # Kind 1 (bound): with `min_games` games a player gets a rating, and not before.
            if row["rating"] is None and row["games"] >= data["min_games"]:
                return f"{name}: enough games, but no rating"
            if row["rating"] is not None and row["games"] < data["min_games"]:
                return f"{name}: a rating with too few games"
        elif row["rating"] is None:
            return f"{name}: lost the rating"
        if row["rating"] is not None:
            # Kind 1 (bounds): a peak never falls and is never below the rating.
            if row["peak"] < row["rating"] or row["peak"] < (old["peak"] or row["peak"]):
                return f"{name}: the peak is too low"
        if old["rating"] is not None:
            # Kind 1 (bounds): a game is worth 900 points at most, times 40 / 1000. Who is in no game at all can only fall, by
            # `decay` in the periods after the first `grace` at most, and not below `floor`.
            most = 36 * added
            least = most + data["decay"] * (periods if seen[name] else max(0, periods - data["grace"]))
            if not old["rating"] - least <= row["rating"] <= old["rating"] + most:
                return f"{name}: the rating changed by {row['rating'] - old['rating']}, which is too much"
            if not seen[name] and row["rating"] < min(old["rating"], data["floor"]):
                return f"{name}: fell below the floor without a game"
    # Kind 2: if everybody with a rating has the same factor and nobody loses points for not playing, what one player gains the
    # other loses. Only the rounding can add up: half a point per player and period played.
    then = [player for player in data["players"] if player["rating"] is not None]
    after = {row["name"]: row for row in output}
    level = (all(player["peak"] >= data["top"] for player in then)
             or (all(after[player["name"]]["peak"] < data["top"] for player in then)
                 and all(player["games"] >= data["new_until"] for player in then)))
    if level and len(then) == len(rated_at_last) and (data["decay"] == 0 or data["grace"] >= periods):
        gained = sum(after[player["name"]]["rating"] - player["rating"] for player in then)
        names = {player["name"] for player in then}
        if 2 * abs(gained) > sum(len(_played(games) & names) for games in data["periods"]):
            return f"the players gained {gained} points from each other"
    return None


def changes(data, rng):
    made = [("same", _same(data, rng)), ("strangers", _strangers(data, rng)), ("idle", _idle(data))]
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def _fits(data):
    return (len(data["players"]) <= 40 and len(data["periods"]) <= 24 and all(len(games) <= 100 for games in data["periods"])
            and all(0 <= data[key] <= 4000 for key in ("top", "floor"))
            and all(p["rating"] is None or 0 <= p["rating"] <= p["peak"] <= 4000 for p in data["players"]))


def _same(data, rng):
    """Other names in the same order, all ratings moved, the games in another order, and games that must not count."""
    names = sorted(player["name"] for player in data["players"])
    fresh = set()
    while len(fresh) < len(names):
        fresh.add("".join(rng.choice("abcxyz") for _ in range(rng.randint(1, 12))))
    new = dict(zip(names, sorted(fresh)))
    more = rng.choice([-100, -37, -1, 1, 50, 111])
    known = [player for player in data["players"] if player["rating"] is not None]
    lowest = min([data["top"], data["floor"], *(player["rating"] for player in known)])
    highest = max([data["top"], data["floor"], *(player["peak"] for player in known)])
    if not 0 <= lowest + more <= highest + more <= 4000:
        more = 0
    players = [{"name": new[p["name"]], "rating": None if p["rating"] is None else p["rating"] + more,
                "peak": None if p["peak"] is None else p["peak"] + more, "games": p["games"]} for p in data["players"]]
    rng.shuffle(players)
    unrated = [player["name"] for player in data["players"] if player["rating"] is None]
    periods = []
    for number, games in enumerate(data["periods"]):
        # Another order, but the games of a pair stay in theirs, as the first `pair_limit` count.
        by_pair = {}
        for game in games:
            by_pair.setdefault(frozenset((game["a"], game["b"])), []).append(game)
        turns = [pair for pair, of_pair in by_pair.items() for _ in of_pair]
        rng.shuffle(turns)
        queues = {pair: iter(of_pair) for pair, of_pair in by_pair.items()}
        mixed = [next(queues[pair]) for pair in turns]
        met = Counter(frozenset((game["a"], game["b"])) for game in games if not game["forfeit"])
        full = [pair for pair, count in met.items() if count >= data["pair_limit"]]
        extra = []
        for pair in full:  # beyond the limit
            a, b = sorted(pair)
            extra.append({"a": a, "b": b, "winner": rng.choice([a, b]), "forfeit": False})
        if number == 0 and len(unrated) > 1:  # neither has a rating
            a, b = rng.sample(unrated, 2)
            mixed.append({"a": a, "b": b, "winner": a, "forfeit": False})
        for winner in sorted(_played(games))[:3]:  # forfeited, won by somebody who takes part anyway
            loser = rng.choice([name for name in names if name != winner])
            mixed.insert(rng.randint(0, len(mixed)), {"a": winner, "b": loser, "winner": winner, "forfeit": True})
        periods.append([{"a": new[a], "b": new[b], "winner": new.get(game["winner"]), "forfeit": game["forfeit"]}
                        for game in mixed + extra
                        for a, b in [(game["a"], game["b"]) if rng.random() < 0.5 else (game["b"], game["a"])]])
    return data | {"players": players, "periods": periods, "top": data["top"] + more, "floor": data["floor"] + more}


def _idle(data):
    return data | {"periods": data["periods"] + [[] for _ in range(data["grace"] + 1)]}


def _strangers(data, rng):
    """New players who only meet each other, all rated games in one period. In every period each of them wins a forfeited game,
    so nobody loses points for not playing."""
    if not data["periods"] or any(player["name"].startswith(FRESH) for player in data["players"]):
        return None
    top, new_until, need = data["top"], data["new_until"], data["min_games"]
    players, games = [], []

    def join(name, rating, peak=None, played=500):
        players.append({"name": FRESH + name, "rating": rating, "peak": rating if peak is None else peak, "games": played})

    def meet(a, b, winner=None):
        a, b = FRESH + a, FRESH + b
        games.append({"a": a, "b": b, "winner": winner and FRESH + winner, "forfeit": False})

    level = min(2000, data["floor"] + rng.randint(200, 600))  # above `floor`, where not playing would cost points
    join("a", level + 24)  # a little stronger than three opponents, and only draws
    for name in "bcd":
        join(name, level)
        meet("a", name)
    join("e", level + 400, 4000)  # stronger by the limit, and by more than it
    join("f", level + 400 + rng.randint(1, 1500), 4000)
    join("g", level, 4000)
    join("h", level, 4000)
    meet("e", "g", rng.choice(["e", "g"]))
    meet("f", "h", "f" if games[-1]["winner"] == FRESH + "e" else "h")
    if top >= 300:  # top players, one by the peak alone
        lower = top - rng.randint(1, 300)
        join("i", lower, top)
        join("j", lower)
        join("k", top, top)
        join("l", top)
        meet("i", "j", "i")
        meet("k", "l", "k")
    if new_until and top > 1:  # just new, just not new any more
        join("m", top // 2, None, new_until - 1)
        join("n", top // 2, None, new_until)
        for name in "op":
            join(name, top // 2)
        meet("m", "o", "m")
        meet("n", "p", "n")
    if need <= 8:  # one without a rating, who plays just enough draws, the last against somebody a point weaker
        for n in range(need):
            join("r" + "abcdefgh"[n], level - (n == need - 1 and need > 1))
            meet("q", "r" + "abcdefgh"[n])
        join("q", None, None, 0)
    rng.shuffle(games)
    rng.shuffle(players)
    names = [player["name"] for player in players]
    round_of_forfeits = [{"a": a, "b": b, "winner": a, "forfeit": True} for a, b in zip(names, names[1:] + names[:1])]
    chosen = rng.choice([0, len(data["periods"]) - 1])
    periods = []
    for number, old in enumerate(data["periods"]):
        added = round_of_forfeits + (games if number == chosen else [])
        periods.append(old + added if rng.random() < 0.5 else added + old)
    return data | {"players": players + data["players"], "periods": periods}


def compare(name, data, output, changed, changed_output):
    if name == "same":
        # Kind 3: other names in the same alphabetical order, another order of players, sides and games, and the same amount
        # added to all ratings, peaks, `top` and `floor` (only differences count). No effect at all have: games beyond
        # `pair_limit`, forfeited games won by somebody who takes part anyway, a game of two players without a rating.
        more = changed["top"] - data["top"]
        new = dict(zip(sorted(row["name"] for row in output), sorted(row["name"] for row in changed_output)))
        want = [{"name": new[row["name"]], "rating": None if row["rating"] is None else row["rating"] + more,
                 "peak": None if row["peak"] is None else row["peak"] + more, "games": row["games"]} for row in output]
        wrong = next((old["name"] for old, a, b in zip(output, want, changed_output) if a != b), None)
        return wrong and f"same: the entry of {wrong} doesn't follow"
    if name == "idle":
        # Kind 3: `grace` + 1 periods without games. Nobody's games or peak change, nor anything of a player without a rating.
        after, floor = {row["name"]: row for row in changed_output}, data["floor"]
        here = _played(data["periods"][-1]) if data["periods"] else {row["name"] for row in output}
        for row in output:
            new, old = after[row["name"]], row["rating"]
            if (row["games"], row["peak"]) != (new["games"], new["peak"]) or (old is None) != (new["rating"] is None):
                return f"idle: {row['name']} changed without a game"
            if old is None:
                continue
            # Kind 3: the last of these periods costs everybody `decay`, down to `floor`; who took part just before them loses
            # exactly that ("in each period after the first `grace`"), others may lose more.
            less = old if old <= floor else max(floor, old - data["decay"])
            if new["rating"] > less or (row["name"] in here and new["rating"] != less):
                return f"idle: {row['name']} went from {old} to {new['rating']}"
        return None
    if name == "strangers":
        # Kind 3: players who never meet the others have no effect on them.
        if [row for row in changed_output if not row["name"].startswith(FRESH)] != output:
            return "strangers: new players who only meet each other changed the others"
        start = {player["name"][2:]: player for player in changed["players"] if player["name"].startswith(FRESH)}
        after = {row["name"][2:]: row for row in changed_output if row["name"].startswith(FRESH)}
        gain = {key: after[key]["rating"] - start[key]["rating"] for key in start if start[key]["rating"] is not None}
        # Kind 3 (a bound): the change is rounded once, so three draws against slightly weaker players cost a point or more, even
        # if each alone would cost less than half a point.
        if gain["a"] >= 0 or min(gain[key] for key in "bcd") < 0:
            return "strangers: draws against weaker players must cost something in all"
        # Kind 3: a difference of more than 400 counts as 400, for both players.
        if gain["e"] != gain["f"] or gain["g"] != gain["h"]:
            return "strangers: a difference of more than 400 doesn't count as 400"
        # Kind 3: whoever has a peak of `top` is a top player, whatever the present rating.
        if "i" in gain and gain["i"] != gain["k"]:
            return "strangers: two top players with the same result changed differently"
        # Kind 3 (a bound): with one game fewer than `new_until` a player is new and moves more than one with `new_until` games.
        if "m" in gain and not gain["m"] > gain["n"] > 0:
            return "strangers: a new player must gain more than one who isn't new"
        # Kind 3: forfeited games are not rated, so only the other games are added.
        for key, player in start.items():
            if key not in "q" and not key.startswith("r") and after[key]["games"] - player["games"] != (3 if key == "a" else 1):
                return f"strangers: wrong number of games for {FRESH + key}"
        if "q" in after:
            # Kind 3: a game against a player without a rating changes neither rating nor games.
            opponents = [key for key in start if key.startswith("r")]
            if any(gain[key] or after[key]["games"] != start[key]["games"] for key in opponents):
                return "strangers: a game against a player without a rating changed something"
            # Kind 3: a draw is worth the opponent's rating. All of them are equal but for one that is a point lower, so the
            # average, rounded down, is that lower one. The games played so far become the player's games.
            lowest = min(start[key]["rating"] for key in opponents)
            if (after["q"]["rating"], after["q"]["peak"], after["q"]["games"]) != (lowest, lowest, len(opponents)):
                return "strangers: wrong first rating after draws"
    return None
