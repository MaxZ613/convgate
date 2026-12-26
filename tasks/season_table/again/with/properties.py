"""What must hold for every right answer. Kinds: 1 a fact about the output, 2 a conserved total, 3 the effect of a change."""
import copy
from collections import Counter
from datetime import date, timedelta
from itertools import combinations

KEYS = {"rank", "player", "points", "starts", "dropped"}
FIRST_DAY, LAST_DAY = date(2000, 1, 1), date(2099, 12, 31)


# ---- reading the input

def _spans(event):
    """{player: (first place taken, place after the last one taken by the tied group)}, finishers only."""
    tied = Counter(r["place"] for r in event["results"])
    return {r["player"]: (r["place"], r["place"] + tied[r["place"]]) for r in event["results"] if r["place"] is not None}


def _starts(data):
    return Counter(r["player"] for e in data["events"] for r in e["results"])


def _out_days(data):
    """{player: days of the disqualifications}"""
    found = {player: set() for player in _starts(data)}
    for event in data["events"]:
        for r in event["results"]:
            if r["place"] is None:
                found[r["player"]].add(event["day"])
    return found


def _early(data):
    return sum(e["day"] <= data["half_until"] for e in data["events"])


def _padded(points):
    return points + [0] * (30 - len(points))


# ---- one output

def check(data, output):
    # Kind 1: the output is a list of objects with exactly the keys shown, and numbers are integers.
    if type(output) is not list:
        return "not a list"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "an entry does not have exactly the right keys"
        if type(row["player"]) is not str or type(row["points"]) is not int or type(row["starts"]) is not int:
            return "a field has the wrong type"
        if row["rank"] is not None and type(row["rank"]) is not int:
            return "a rank is neither an integer nor null"
        if type(row["dropped"]) is not list or any(type(day) is not str for day in row["dropped"]):
            return "dropped is not a list of days"

    # Kind 1: every player with at least one result is in the table, once.
    names = [row["player"] for row in output]
    if len(set(names)) != len(names) or set(names) != set(_starts(data)):
        return "the players are not those of the input, once each"

    # Kind 1: ranked players come first, the others follow in alphabetical order.
    ranked = [row for row in output if row["rank"] is not None]
    others = [row for row in output if row["rank"] is None]
    if output != ranked + others:
        return "a player who is not ranked comes before a ranked one"
    if any(a["player"] > b["player"] for a, b in zip(others, others[1:])):
        return "the players who are not ranked are not in alphabetical order"

    # Kind 1: players share a rank or have the rank of their position; within a rank the order is alphabetical.
    for i, row in enumerate(ranked):
        shares = i > 0 and row["rank"] == ranked[i - 1]["rank"]
        if not shares and row["rank"] != i + 1:
            return "a rank is neither shared with the player before nor the position in the table"
        if shares and row["player"] < ranked[i - 1]["player"]:
            return "players who share a rank are not in alphabetical order"
        # Kind 1: ranked by season points, highest first; only players with equal season points can share a rank.
        if i and row["points"] > ranked[i - 1]["points"]:
            return "a ranked player has more points than the one before"
        if shares and row["points"] != ranked[i - 1]["points"]:
            return "players with different points share a rank"

    # Kind 1: only players with fewer than min_starts starts are not ranked (one direction).
    if any(row["starts"] >= data["min_starts"] for row in others):
        return "a player with enough starts is not ranked"
    # Kind 1: whoever is not ranked has fewer starts than everyone who is.
    if ranked and others and max(r["starts"] for r in others) >= min(r["starts"] for r in ranked):
        return "a player who is not ranked has as many starts as a ranked one"

    # Kind 2: each result is one start, so the starts add up to the number of results.
    if sum(row["starts"] for row in output) != sum(len(e["results"]) for e in data["events"]):
        return "the starts don't add up to the number of results"

    out_days = _out_days(data)
    finishes = {name: [] for name in names}
    for event in data["events"]:
        for player, span in _spans(event).items():
            finishes[player].append((event["day"], span, event["day"] <= data["half_until"]))
    for row in output:
        name, dropped = row["player"], row["dropped"]
        # Kind 1: dropped holds days of the player's own results, earliest first, without repeats.
        if any(a >= b for a, b in zip(dropped, dropped[1:])):
            return f"the dropped days of {name} are not in order"
        # Kind 1: a disqualification is never dropped.
        if not set(dropped) <= {day for day, _, _ in finishes[name]}:
            return f"a dropped day of {name} is not a day on which the player got a place"
        # Kind 1, an upper bound: no more than best results count, unless there are more disqualifications.
        if row["starts"] - len(dropped) > max(data["best"], len(out_days[name])):
            return f"too many results of {name} count"
        # Kind 1, bounds: no result earns more than the first entry of points, and none less than 0.
        if not 0 <= row["points"] <= data["points"][0] * (row["starts"] - len(dropped)):
            return f"the points of {name} are out of bounds"
        # Kind 1: the results with the most points count, the later day first between equals. So a result is dropped before
        # a later one with places at least as good that is worth full points or also half.
        for day, span, early in finishes[name]:
            if day in dropped:
                for other, worse, other_early in finishes[name]:
                    if (other < day and other not in dropped and span[0] <= worse[0] and span[1] <= worse[1]
                            and (other_early or not early)):
                        return f"{name}: {day} is dropped, but {other} is earlier and no better"

    # Kind 2: tied players share the points of the places they take up, so an event hands out the points of the places taken,
    # less than one point per tied player lost to rounding; early events hand out half, rounded up for each result.
    low = high = 0
    for event in data["events"]:
        spans = _spans(event)
        pot = sum(data["points"][:len(spans)])
        least, most = pot - (len(spans) - len(set(spans.values()))), pot
        if event["day"] <= data["half_until"]:
            least, most = (least + 1) // 2, (most + len(spans)) // 2
        low, high = low + max(0, least), high + most
    total = sum(row["points"] for row in output)
    if total > high:
        return "the players have more points than the events hand out"
    if total < low and not any(row["dropped"] for row in output):
        return "nothing is dropped, but the players have fewer points than the events hand out"
    return None


# ---- changed inputs

def changes(data, rng):
    makers = [_rewritten, _all_out, _all_count, _starts_asked, _half, _places, _more_points]
    rng.shuffle(makers)
    made = [maker(data, rng) for maker in makers]
    return [change for change in made if change]


def _iso(day):
    return day.isoformat()


def _mirror(name):
    return "".join(chr(ord("a") + ord("z") - ord(letter)) for letter in name)


def _rewritten(data, rng):
    new = copy.deepcopy(data)
    new["events"].sort(key=lambda e: e["day"])
    early = _early(data)
    start = date(rng.randint(2000, 2097), 2, 1)
    days = [start + timedelta(days=n) for n in sorted(rng.sample(range(500), len(new["events"])))]
    for event, day in zip(new["events"], days):
        event["day"] = _iso(day)
        for r in event["results"]:
            r["player"] = _mirror(r["player"])
        rng.shuffle(event["results"])
    if early and (early == len(days) or rng.random() < 0.6):
        cut_off = days[early - 1]
    elif days:
        cut_off = days[early] - timedelta(days=1)
    else:
        cut_off = start
    new["half_until"] = _iso(cut_off)
    rng.shuffle(new["events"])
    if len(new["points"]) < 30:
        new["points"] += [0] * rng.randint(1, 30 - len(new["points"]))
    return "rewritten", new


def _all_out(data, rng):
    players = sorted(_starts(data))
    if not players or len(players) > 30 or len(data["events"]) > 29 or data["best"] > 29 or data["min_starts"] > 29:
        return None
    used = {e["day"] for e in data["events"]}
    near = date.fromisoformat(rng.choice(sorted(used)))
    free = [day for n in range(-40, 41) if FIRST_DAY <= (day := near + timedelta(days=n)) <= LAST_DAY and _iso(day) not in used]
    if not free:
        return None
    new = copy.deepcopy(data)
    rng.shuffle(players)
    event = {"day": _iso(rng.choice(free)), "results": [{"player": player, "place": None} for player in players]}
    new["events"].insert(rng.randint(0, len(new["events"])), event)
    new["best"] += 1
    new["min_starts"] += 1
    return "all out once", new


def _all_count(data, rng):
    if not _starts(data):
        return None
    new = copy.deepcopy(data)
    new["best"] = max(_starts(data).values())
    return "all count", new


def _starts_asked(data, rng):
    if not _starts(data):
        return None
    new = copy.deepcopy(data)
    most = max(_starts(data).values())
    new["min_starts"] = most + 1 if most < 30 and rng.random() < 0.35 else 0
    return ("none ranked" if new["min_starts"] else "all ranked"), new


def _half(data, rng):
    if not data["events"]:
        return None
    days = [e["day"] for e in data["events"]]
    new = copy.deepcopy(data)
    early = _early(data)
    taken = max(len(_spans(e)) for e in data["events"])
    if not early and data["points"][0] <= 500 and _padded(data["points"])[:taken].count(0) == 0 and rng.random() < 0.75:
        new["points"] = [max(0, 2 * value - 1) for value in data["points"]]
        new["half_until"] = max(days)
        return "twice less one, then half", new
    if early < len(days) and (rng.random() < 0.5 or not early or min(days) == _iso(FIRST_DAY)):
        new["half_until"] = max(days)
        return "all early", new
    if min(days) == _iso(FIRST_DAY):
        return None
    new["half_until"] = _iso(date.fromisoformat(min(days)) - timedelta(days=1))
    return "none early", new


def _groups(event):
    found = {}
    for r in event["results"]:
        if r["place"] is not None:
            found.setdefault(r["place"], []).append(r)
    return [found[place] for place in sorted(found)]


def _places(data, rng):
    new = copy.deepcopy(data)
    points = _padded(data["points"])
    level = sum(value == points[0] for value in points)  # so many places earn as much as the first
    options = []
    for event in new["events"]:
        groups = _groups(event)
        if len(groups) > 1 and len(groups[0]) + len(groups[1]) <= level:
            options += [(event, "swap"), (event, "join")]
        if groups and 1 < len(groups[0]) <= level:
            options.append((event, "part"))
    if options:
        rng.shuffle(options)
        done = []
        for event, how in options[:rng.randint(1, len(options))]:
            if any(event is other for other in done):
                continue
            done.append(event)
            groups = _groups(event)
            if how == "swap":
                a, b = rng.choice(groups[0]), rng.choice(groups[1])
                a["place"], b["place"] = b["place"], a["place"]
            elif how == "join":
                for r in groups[1]:
                    r["place"] = 1
            else:
                for r in rng.sample(groups[0], len(groups[0]))[1:]:
                    r["place"] = 2
        return "first places", new

    for event in new["events"]:
        groups = _groups(event)
        options += [(groups[i], groups[i + 1]) for i in range(len(groups) - 1)]
        options += [(group, None) for group in groups if len(group) > 1]
    if not options:
        return None
    front, back = rng.choice(options)
    if back:
        for r in back:
            r["place"] = front[0]["place"]
    else:
        keep = rng.randint(1, len(front) - 1)
        for r in rng.sample(front, len(front))[keep:]:
            r["place"] += keep
    return "tied or parted", new


def _more_points(data, rng):
    if not _starts(data) or data["points"][0] > 998:
        return None
    new = copy.deepcopy(data)
    more = 2 * rng.randint(1, min(10, (1000 - data["points"][0]) // 2))
    new["points"] = [value + more for value in _padded(data["points"])]
    return "more points", new


# ---- two outputs

def _rows(output):
    return {row["player"]: row for row in output}


def _same(before, after, *fields):
    """Why the two rows differ in one of the fields, or None."""
    for field in fields:
        if before[field] != after[field]:
            return f"{field} of {before['player']} went from {before[field]} to {after[field]}"
    return None


def _order(rows, names):
    """The ranks of these players among themselves."""
    ranks = sorted({rows[name]["rank"] for name in names})
    return {name: ranks.index(rows[name]["rank"]) for name in names}


def compare(name, data, output, changed, changed_output):
    old, new = _rows(output), _rows(changed_output)
    return COMPARE[name](data, old, changed, new)


def _cmp_rewritten(data, old, changed, new):
    # Kind 3: only the order of the days and the side of half_until matter; events and results are in no particular order;
    # places beyond the end of points earn 0, so zeros added there change nothing; names only order the rows.
    days = dict(zip(sorted(e["day"] for e in data["events"]), sorted(e["day"] for e in changed["events"])))
    for player, row in old.items():
        moved = {**row, "dropped": [days[day] for day in row["dropped"]]}
        if problem := _same(moved, new[_mirror(player)], "rank", "points", "starts", "dropped"):
            return f"only days, names and order were rewritten, but {problem}"
    return None


def _cmp_all_out(data, old, changed, new):
    # Kind 3: a disqualification is a start, earns 0, is never dropped and uses up one of the best results. Everyone gets one,
    # with best and min_starts one higher: each player has one more start and nothing else changes.
    for player, row in old.items():
        if problem := _same({**row, "starts": row["starts"] + 1}, new[player], "rank", "points", "starts", "dropped"):
            return f"everyone was disqualified once more and best went up by one, but {problem}"
    return None


def _cmp_all_count(data, old, changed, new):
    out_days = _out_days(data)
    winners = {r["player"] for e in data["events"] for r in e["results"] if r["place"] == 1}
    for player, row in old.items():
        # Kind 3: with best as high as the most starts, all results count and none is dropped; starts stay.
        if new[player]["dropped"]:
            return f"all results count, but {player} has dropped ones"
        if problem := _same(row, new[player], "starts"):
            return f"only best changed, but {problem}"
        # Kind 3: whoever had nothing dropped keeps the same points, the others don't lose any.
        if new[player]["points"] < row["points"] or not row["dropped"] and new[player]["points"] != row["points"]:
            return f"more results count, but the points of {player} went from {row['points']} to {new[player]['points']}"
        # Kind 3: the results with the most points count, so on average they earn no less than all results do.
        finishes = row["starts"] - len(out_days[player])
        if row["points"] * finishes < new[player]["points"] * (finishes - len(row["dropped"])):
            return f"the results of {player} that count earn less than the average"
    # Kind 3: the points are now those of all results, the second tie-break. Players who shared a rank have the same;
    # of two with equal season points, the one ahead has more, or has a first place.
    ranked = [row for row in old.values() if row["rank"] is not None]
    for a, b in combinations(ranked, 2):
        if a["points"] == b["points"]:
            one, two = new[a["player"]]["points"], new[b["player"]]["points"]
            if a["rank"] == b["rank"] and one != two:
                return f"{a['player']} and {b['player']} shared a rank with different points of all results"
            if a["rank"] < b["rank"] and one <= two and a["player"] not in winners:
                return f"{a['player']} was ahead of {b['player']} without a first place or more points of all results"
    return None


def _cmp_all_ranked(data, old, changed, new):
    # Kind 3: min_starts only decides who is ranked. At 0 everyone is, and those who were keep their order.
    for player, row in old.items():
        if new[player]["rank"] is None:
            return f"min_starts is 0, but {player} is not ranked"
        if problem := _same(row, new[player], "points", "starts", "dropped"):
            return f"only min_starts changed, but {problem}"
    before = [player for player, row in old.items() if row["rank"] is not None]
    if _order(old, before) != _order(new, before):
        return "only min_starts changed, but the order of the ranked players did too"
    return None


def _cmp_none_ranked(data, old, changed, new):
    # Kind 3: min_starts only decides who is ranked. Above the most starts nobody is.
    for player, row in old.items():
        if new[player]["rank"] is not None:
            return f"min_starts was raised above all starts, but {player} is ranked"
        if problem := _same(row, new[player], "points", "starts", "dropped"):
            return f"only min_starts changed, but {problem}"
    return None


def _cmp_undone(data, old, changed, new):
    # Kind 3: early results are worth half, rounded up. With every entry p of points now 2p - 1 and all events early
    # instead of none, each result is worth what it was, and nothing changes.
    for player, row in old.items():
        if problem := _same(row, new[player], "rank", "points", "starts", "dropped"):
            return f"the points were doubled less one and then halved, but {problem}"
    return None


def _cmp_half(data, old, changed, new):
    # Kind 3: early results are worth half, rounded up. The more events are early, the fewer points, but at least half;
    # from none early to all early, rounding adds at most half a point for each result that counts.
    out_days = _out_days(data)
    more_early = _early(changed) > _early(data)
    for player, row in old.items():
        if problem := _same(row, new[player], "starts"):
            return f"only half_until changed, but {problem}"
        full, half = row["points"], new[player]["points"]
        if not more_early:
            full, half = half, full
        if not half <= full <= 2 * half:
            return f"{player} has {full} points and {half} with more events early"
        counting = row["starts"] - len(row["dropped"]) - len(out_days[player])
        if {_early(data), _early(changed)} == {0, len(data["events"])} and 2 * half > full + counting:
            return f"{player} has {full} points with no event early and {half} with all"
    return None


def _cmp_first_places(data, old, changed, new):
    # Kind 3: the places exchanged, joined or parted all earn the same, so only first places change, and nothing but ranks can.
    gained = Counter()
    for event, other in zip(data["events"], changed["events"]):
        after = {r["player"]: r["place"] for r in other["results"]}
        for r in event["results"]:
            if r["player"] in old and event["day"] not in old[r["player"]]["dropped"]:
                gained[r["player"]] += (after[r["player"]] == 1) - (r["place"] == 1)
    for player, row in old.items():
        if problem := _same(row, new[player], "points", "starts", "dropped"):
            return f"only places with the same points changed, but {problem}"
    # Kind 3: first places among the results that count separate players with equal points, shared ones included. Two players
    # who gained as many keep their order; one who was level or ahead and gained more is ahead.
    ranked = [row for row in old.values() if row["rank"] is not None]
    for a, b in combinations(ranked, 2):
        before = b["rank"] - a["rank"]
        after = new[b["player"]]["rank"] - new[a["player"]]["rank"]
        more = gained[a["player"]] - gained[b["player"]] if a["points"] == b["points"] else 0
        if more < 0:
            before, after, more = -before, -after, -more
        if more == 0 and ((before > 0) != (after > 0) or (before < 0) != (after < 0)):
            return f"{a['player']} and {b['player']} gained as many first places that count, but their order changed"
        if more and before >= 0 and after <= 0:
            return f"of {a['player']} and {b['player']}, the one who gained first places is not ahead"
    return None


def _cmp_tied(data, old, changed, new):
    better, worse = set(), set()
    for event, other in zip(data["events"], changed["events"]):
        before, after = _spans(event), _spans(other)
        for player, span in before.items():
            if span != after[player]:
                (better if after[player] <= span and after[player][1] <= span[1] else worse).add(player)
    # Kind 3: tied players share the points of the places they take up together, so nobody else's row or order changes.
    rest = [player for player in old if player not in better | worse]
    for player in rest:
        if problem := _same(old[player], new[player], "points", "starts", "dropped"):
            return f"only places of others changed, but {problem}"
    rest = [player for player in rest if old[player]["rank"] is not None]
    if _order(old, rest) != _order(new, rest):
        return "the order of players whose places did not change did"
    # Kind 3: a share of better places earns no less, a share of worse ones no more.
    if any(new[player]["points"] < old[player]["points"] for player in better):
        return "a player got better places and lost points"
    if any(new[player]["points"] > old[player]["points"] for player in worse):
        return "a player got worse places and gained points"
    # Kind 2: the group shares the same points as before, up to less than one point for each of them.
    group = better | worse
    if not any(old[player]["dropped"] or new[player]["dropped"] for player in group):
        if abs(sum(new[player]["points"] - old[player]["points"] for player in group)) >= len(group):
            return "the players who share the same places have a different total"
    return None


def _cmp_more_points(data, old, changed, new):
    # Kind 3: every place earns the same number of points more, so each result with a place does, or half of it if early.
    # The points rise by that much for each result that counts; if all are early or none is, the same results are dropped.
    more = changed["points"][0] - data["points"][0]
    early, out_days = _early(data), _out_days(data)
    least = more // 2 if early else more
    most = more // 2 if early == len(data["events"]) else more
    for player, row in old.items():
        if problem := _same(row, new[player], "starts", *(["dropped"] if least == most else [])):
            return f"every place earns {more} more, but {problem}"
        counting = row["starts"] - len(row["dropped"]) - len(out_days[player])
        if not least * counting <= new[player]["points"] - row["points"] <= most * counting:
            return f"every place earns {more} more, but {player} went from {row['points']} to {new[player]['points']}"
    return None


COMPARE = {
    "rewritten": _cmp_rewritten,
    "all out once": _cmp_all_out,
    "all count": _cmp_all_count,
    "all ranked": _cmp_all_ranked,
    "none ranked": _cmp_none_ranked,
    "twice less one, then half": _cmp_undone,
    "all early": _cmp_half,
    "none early": _cmp_half,
    "first places": _cmp_first_places,
    "tied or parted": _cmp_tied,
    "more points": _cmp_more_points,
}
