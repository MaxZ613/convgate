"""What must hold for every right answer. The number in a comment is the kind of property (1, 2 or 3), then the spec's rule."""
import copy
from collections import Counter
from datetime import date, timedelta

KEYS = {"rank", "player", "points", "starts", "dropped"}
FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()


# ---------------------------------------------------------------- one output

def check(data, output):
    took_part = _took_part(data)
    # 1: a list with one entry per player with a result, with exactly the keys and types shown
    if type(output) is not list:
        return "the output is not a list"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(row["player"]) is not str or type(row["points"]) is not int or type(row["starts"]) is not int:
            return "player, points or starts has the wrong type"
        if row["rank"] is not None and type(row["rank"]) is not int:
            return "a rank is neither a whole number nor null"
        if type(row["dropped"]) is not list or any(type(day) is not str for day in row["dropped"]):
            return "dropped is not a list of days"
    names = [row["player"] for row in output]
    if len(set(names)) < len(names) or set(names) != set(took_part):
        return "the entries are not one per player with a result"
    return _row_problem(data, output, took_part) or _order_problem(data, output) or _total_problem(data, output, took_part)


def _row_problem(data, output, took_part):
    for row in output:
        who, dropped = row["player"], row["dropped"]
        blocks = took_part[who]
        # 1: dropped days are earliest first, without repeats, and days on which the player has a result
        if any(a >= b for a, b in zip(dropped, dropped[1:])) or not set(dropped) <= set(blocks):
            return f"the dropped days of {who} are out of order, repeated or not days of the player"
        # 1: a disqualification is never dropped
        if any(blocks[day] is None for day in dropped):
            return f"a disqualification of {who} is dropped"
        # 1 (bound): `best` results count, or all of them if there are fewer
        if dropped and row["starts"] - len(dropped) < data["best"]:
            return f"{who} has dropped results but fewer than best that count"
        # 1 (bound): no result earns more than the first place, a disqualification earns 0
        kept = [day for day, block in blocks.items() if block and day not in dropped]
        if not 0 <= row["points"] <= len(kept) * data["points"][0]:
            return f"{who} has more points than the results that count can earn, or fewer than 0"
        # 1: the results with the most points count, and between equal ones the later. A later result whose places are
        # all listed with at least as much is never dropped while the earlier one counts
        for lost in dropped:
            for day in kept:
                if day < lost and (
                        blocks[lost] == blocks[day] or _listed(data, sum(blocks[lost]) - 1) >= _listed(data, blocks[day][0])):
                    return f"{who} drops {lost}, but an earlier result that can't be better, {day}, counts"
    return None


def _order_problem(data, output):
    ranked = [row for row in output if row["rank"] is not None]
    # 1: ranked players come first, the others follow in alphabetical order
    if any(row["rank"] is None for row in output[:len(ranked)]):
        return "a player without a rank comes before a ranked one"
    rest = [row["player"] for row in output[len(ranked):]]
    if rest != sorted(rest):
        return "the players without a rank are not in alphabetical order"
    # 1 (bound): players with fewer than min_starts starts are not ranked
    if any(row["starts"] < data["min_starts"] for row in ranked):
        return "a player with too few starts is ranked"
    for i, row in enumerate(ranked):
        before = ranked[i - 1] if i else None
        # 1: ranks are 1, 2, 2, 4
        if row["rank"] != i + 1 and (before is None or row["rank"] != before["rank"]):
            return "the ranks do not run like 1, 2, 2, 4"
        if before:
            # 1: highest season points first
            if row["points"] > before["points"]:
                return "a player is ranked below one with fewer points"
            # 1: players who share a rank have equal points and are in alphabetical order
            if row["rank"] == before["rank"]:
                if row["points"] != before["points"]:
                    return "players with different points share a rank"
                if row["player"] < before["player"]:
                    return "players who share a rank are not in alphabetical order"
    return None


def _total_problem(data, output, took_part):
    # 2: each result is a start, so all starts add up to the number of results
    if sum(row["starts"] for row in output) != sum(len(event["results"]) for event in data["events"]):
        return "the starts do not add up to the number of results"
    # 2: the points of the places taken are handed out to the finishers, up to rounding (down for ties, up for halves)
    low = high = 0  # in half points
    for event in data["events"]:
        places = [r["place"] for r in event["results"] if r["place"] is not None]
        pot, lost = sum(data["points"][:len(places)]), len(places) - len(set(places))
        if event["day"] <= data["half_until"]:
            low, high = low + pot - lost, high + pot + len(places)
        else:
            low, high = low + 2 * (pot - lost), high + 2 * pot
    if 2 * sum(row["points"] for row in output) > high:
        return "the players have more points than were handed out"
    # 2: the same total from below. Dropped results are on average worth no more than those that count
    most = 0
    for row in output:
        kept = sum(block is not None for block in took_part[row["player"]].values()) - len(row["dropped"])
        if row["dropped"] and not kept:
            return None
        most += row["points"] + (row["points"] * len(row["dropped"]) / kept if row["dropped"] else 0)
    if 2 * most < low - 1e-6:
        return "points that were handed out are missing"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [("add", _add(data, rng))]
    made.append(("cutoff", _move_cutoff(data, rng)) if rng.random() < 0.6 else ("tie", _tie(data, rng)))
    made.append(("same", _same(data, rng)) if rng.random() < 0.55 else ("best", _more_count(data, rng)))
    return [(name, changed) for name, changed in made if changed is not None]


def _add(data, rng):
    """New results for some players that leave everyone else's points alone, and a new order of equally paid first places."""
    if rng.random() < 0.6 and (parted := _part_equals(data, rng)):
        return parted
    new = copy.deepcopy(data)
    events = new["events"]
    flat = [(event, top) for event in events if len(top := _flat_top(event, new["points"])) > 1]
    if flat:
        event, top = rng.choice(flat)
        _reorder(event, top, 1, rng)
    names = sorted(_took_part(data))
    chosen = rng.sample(names, rng.randint(min(1, len(names)), (len(names) + 1) // 2))
    if rng.random() < 0.3:
        chosen.append(_new_name(names, rng))
    joint, got_last = [], set()
    for who in chosen:
        way = rng.random()
        free = [i for i, event in enumerate(events)
                if len(event["results"]) < 30 and all(r["player"] != who for r in event["results"])]
        if way >= 0.65:
            free = [i for i in free if i not in got_last]
        if way < 0.35 or not free:
            joint.append(who)
        elif way < 0.65:
            events[rng.choice(free)]["results"].append({"player": who, "place": None})
        else:
            i = rng.choice(free)
            got_last.add(i)
            finishers = sum(r["place"] is not None for r in events[i]["results"])
            events[i]["results"].append({"player": who, "place": finishers + 1})
    day = _free_day(data, rng) if joint and len(events) < 30 else None
    if day:
        joint = joint[:30]
        tied = min(len(joint), rng.choice([1, 2, 2, 3]))
        results = [{"player": who, "place": 1 if i < tied else i + 1} for i, who in enumerate(joint)]
        rng.shuffle(results)
        events.append({"day": day, "results": results})
    return None if new == data else new


def _part_equals(data, rng):
    """Of two players with the same results all season, one becomes the only first of an event whose first places earn the
    same, and the other gets a new result at a place low in the list."""
    parts, points = _took_part(data), data["points"]
    if len(data["events"]) == 30 or points[0] == 0:
        return None
    options = []
    for i, event in enumerate(data["events"]):
        top = sorted(_flat_top(event, points))
        options += [(i, a, b) for a in top for b in top if a != b and parts[a] == parts[b]]
    day = _free_day(data, rng, early=rng.random() < 0.7)
    if not options or day is None:
        return None
    i, a, b = rng.choice(options)
    new = copy.deepcopy(data)
    _reorder(new["events"][i], _flat_top(new["events"][i], points), 1, rng, winner=a)
    place = sum(value > 0 for value in points)
    others = [who for who in sorted(parts) if who not in (a, b)]
    others = rng.sample(others, min(len(others), place - 1))
    while len(others) < place - 1:
        others.append(_new_name(others + list(parts), rng))
    results = [{"player": who, "place": n + 1} for n, who in enumerate([*others, b])]
    rng.shuffle(results)
    new["events"].append({"day": day, "results": results})
    return new


def _move_cutoff(data, rng):
    """The cut-off day passes exactly one event."""
    days = sorted(event["day"] for event in data["events"])
    early = [day for day in days if day <= data["half_until"]]
    late = days[len(early):]
    options = late[:1]
    if early and _number(early[-1]) > FIRST:
        options.append(_text(_number(early[-1]) - 1))
    if not options:
        return None
    return {**copy.deepcopy(data), "half_until": rng.choice(options)}


def _tie(data, rng):
    """Two groups of finishers next to each other become one tied group."""
    options = []
    for i, event in enumerate(data["events"]):
        places = sorted({r["place"] for r in event["results"] if r["place"] is not None})
        options += [(i, a, b) for a, b in zip(places, places[1:]) if a <= len(data["points"])]
    if not options:
        return None
    i, upper, lower = rng.choice(options)
    new = copy.deepcopy(data)
    for result in new["events"][i]["results"]:
        if result["place"] == lower:
            result["place"] = upper
    return new


def _more_count(data, rng):
    if data["best"] == 30:
        return None
    return {**copy.deepcopy(data), "best": rng.choice([data["best"] + 1, 30])}


def _same(data, rng):
    """Other names and days in the same order, everything shuffled, and additions without effect. min_starts may move by 1."""
    new = copy.deepcopy(data)
    names = sorted(_took_part(data))
    fresh = set()
    while len(fresh) < len(names):
        fresh.add("".join(rng.choice("abcxyz") for _ in range(rng.randint(1, 8))))
    renamed = dict(zip(names, sorted(fresh)))
    if len(new["events"]) < 30 and (day := _free_day(data, rng)):
        new["events"].append({"day": day, "results": []})
    for event in new["events"]:
        for first, players in _flat_runs(event, new["points"]):
            _reorder(event, players, first, rng)
        for result in event["results"]:
            result["player"] = renamed[result["player"]]
        rng.shuffle(event["results"])
    new["events"].sort(key=lambda event: event["day"])
    early = sum(event["day"] <= data["half_until"] for event in new["events"])
    gaps = [rng.choice([1, 1, 2, 9, 30, 60]) for _ in range(len(new["events"]) + 1)]
    at = rng.randint(FIRST + 1, LAST - sum(gaps) - 1)
    numbers = [at]
    for gap in gaps:
        numbers.append(numbers[-1] + gap)
    for event, number in zip(new["events"], numbers[1:]):
        event["day"] = _text(number)
    new["half_until"] = _text(rng.choice([numbers[early], numbers[early + 1] - 1]))
    rng.shuffle(new["events"])
    if len(new["points"]) < 30 and rng.random() < 0.5:
        new["points"].append(0)
    else:
        while len(new["points"]) > 1 and new["points"][-1] == 0:
            new["points"].pop()
    if rng.random() < 0.6:
        new["min_starts"] = min(30, max(0, new["min_starts"] + rng.choice([-1, 1])))
    return new


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    old, new = {row["player"]: row for row in output}, {row["player"]: row for row in changed_output}
    return {"add": _compare_add, "cutoff": _compare_cutoff, "tie": _compare_tie,
            "best": _compare_best, "same": _compare_same}[name](data, old, changed, new)


def _compare_add(data, old, changed, new):
    before, after = _took_part(data), _took_part(changed)
    more_total = {}
    for who, row in new.items():
        was = old.get(who) or {"rank": None, "points": 0, "starts": 0, "dropped": []}
        added = [day for day in after[who] if day not in before.get(who, {})]
        # 3: a disqualified or last player takes nobody's place, another event concerns only those in it, and places that
        # earn the same can be handed out in another order: all others keep their results
        if not added:
            more_total[who] = 0
            if problem := _differs(was, row):
                return problem
            continue
        day = added[0]
        place = after[who][day]
        worth = more_total[who] = _worth(changed, day, place)
        out = sum(block is None for block in before.get(who, {}).values())
        gained, extra = row["points"] - was["points"], set(row["dropped"]) - set(was["dropped"])
        # 3: each result is a start, and enough starts give a rank
        if row["starts"] != was["starts"] + 1:
            return f"a new result does not add one start for {who}"
        if row["rank"] is None and (was["rank"] is not None or row["starts"] == data["min_starts"]):
            return f"{who} has one more start and no rank"
        # 3: a result that is dropped stays so when another one is added
        if not set(was["dropped"]) <= set(row["dropped"]):
            return f"a dropped result of {who} counts after another one is added"
        if was["starts"] < data["best"]:
            # 3: with fewer than `best` results all count, so the new one adds its points and nothing is dropped
            if extra or gained != worth:
                return f"a new result of {who} counts, but the points don't rise by its {worth} or a result is dropped"
        elif place is None:
            # 3: a disqualification earns 0, is never dropped, and uses up one of the `best` results if any is left
            if len(extra) != (out < data["best"]):
                return f"a new disqualification of {who} does not use up one of the results that count"
            kept = was["starts"] - out - len(was["dropped"])
            if gained > 0 or -gained * kept > was["points"] or (not extra and gained):
                return f"the points of {who} don't fit a new disqualification"
        else:
            # 3: only `best` count, so one more result means one more dropped, and it is none that is better than the rest
            kept = was["starts"] - out - len(was["dropped"])
            if len(extra) != 1:
                return f"one more result of {who} does not mean one more dropped"
            if extra == {day}:
                if gained or (kept and worth * kept > was["points"]):
                    return f"the new result of {who} is dropped, which doesn't fit the points"
            elif not 0 <= gained <= worth or (worth - gained) * kept > was["points"]:
                return f"the points of {who} don't fit a new result that counts"
    return _order_change(data, old, changed, new, more_total)


def _compare_cutoff(data, old, changed, new):
    low, high = sorted([data["half_until"], changed["half_until"]])
    event = next(event for event in data["events"] if low < event["day"] <= high)
    day, sign = event["day"], 1 if data["half_until"] == low else -1
    parts, more_total = _took_part(data), {}
    for who, row in new.items():
        was, block = old[who], parts[who].get(day)
        full = was if sign == 1 else row  # the entry with the event outside the early season
        # 3: only results of that event change. One that is dropped at its full points is dropped at half of them too
        if block is None or day in full["dropped"]:
            more_total[who] = 0 if block is None else None
            if problem := _differs(was, row):
                return problem
            continue
        lost = sign * (was["points"] - row["points"])
        first, count = block
        most, least = _listed(data, first) // 2, _listed(data, first + count - 1) // 2
        if row["starts"] != was["starts"] or len(row["dropped"]) != len(was["dropped"]):
            return f"the cut-off day changes the number of starts or of dropped results of {who}"
        # 3: up to and including the cut-off day the points are halved, rounded up
        if not (0 if was["dropped"] else least) <= lost <= most:
            return f"the points of {who} don't fit halving the event of {day}"
        more_total[who] = None if was["dropped"] else row["points"] - was["points"]
    return _order_change(data, old, changed, new, more_total)


def _compare_tie(data, old, changed, new):
    before, after = _took_part(data), _took_part(changed)
    moved, more_total = {}, {}
    for who, row in new.items():
        was = old[who]
        day = next((day for day in after[who] if after[who][day] != before[who][day]), None)
        # 3: players outside the tie keep their places and points
        if day is None:
            more_total[who] = 0
            if problem := _differs(was, row):
                return problem
            continue
        gained = row["points"] - was["points"]
        upper = before[who][day][0] == after[who][day][0]
        moved.setdefault(upper, []).append((gained, bool(was["dropped"])))
        more_total[who] = None if was["dropped"] else gained
        if row["starts"] != was["starts"] or len(row["dropped"]) != len(was["dropped"]):
            return f"a tie changes the number of starts or of dropped results of {who}"
        # 3: the points are shared, so the better group can't gain and the other can't lose
        if gained > 0 if upper else gained < 0:
            return f"{who} gains or loses points the wrong way through a tie"
    everyone = [pair for group in moved.values() for pair in group]
    # 3: tied players get the same, so those who were tied before gain or lose the same
    if any(len({gained for gained, drops in group if not drops}) > 1 for group in moved.values()):
        return "players tied before and after don't gain or lose the same"
    # 2: sharing points keeps their sum, up to rounding
    if not any(drops for _, drops in everyone):
        size, change = len(everyone), sum(gained for gained, _ in everyone)
        if not -size < change < size:
            return "the points of the tied players don't keep their sum"
    return _order_change(data, old, changed, new, more_total)


def _compare_best(data, old, changed, new):
    parts = _took_part(data)
    for who, row in new.items():
        was = old[who]
        out = sum(block is None for block in parts[who].values())
        room = max(0, changed["best"] - out) - max(0, data["best"] - out)
        freed, gained = len(was["dropped"]) - len(row["dropped"]), row["points"] - was["points"]
        # 3: a higher `best` lets as many more dropped results count, after the disqualifications
        if row["starts"] != was["starts"] or not set(row["dropped"]) <= set(was["dropped"]):
            return f"a higher best changes the starts of {who} or drops another result"
        if freed != min(room, len(was["dropped"])):
            return f"a higher best does not let the right number of results of {who} count"
        # 3: the results that count now are no better than those that did before
        kept = was["starts"] - out - len(was["dropped"])
        if gained < 0 or (not freed and gained) or (kept and gained * kept > was["points"] * freed):
            return f"the points of {who} don't fit a higher best"
    # 3: players who share a rank are equal in the points of all their results, which are the season points if all count
    if changed["best"] == 30:
        points = {}
        for who, row in old.items():
            if row["rank"] is not None and points.setdefault(row["rank"], new[who]["points"]) != new[who]["points"]:
                return "players share a rank, but the points of all their results differ"
    return _order_change(data, old, changed, new, dict.fromkeys(new, 0))


def _compare_same(data, old, changed, new):
    names = dict(zip(sorted(old), sorted(new)))
    days = dict(zip(*(sorted(event["day"] for event in side["events"] if event["results"]) for side in (data, changed))))
    # 3: order, names and days don't matter beyond their own order, nor do events without results, places that earn 0 at the
    # end of the list, or the order of players whose places earn the same
    moved = {names[who]: {**row, "player": names[who], "dropped": [days[day] for day in row["dropped"]]}
             for who, row in old.items()}
    low, high = sorted([data["min_starts"], changed["min_starts"]])
    for who, row in new.items():
        was = moved[who]
        if problem := _differs(was, row, rank=False):
            return problem
        # 3: a min_starts that is one higher takes the rank from those with exactly one start too few now, and no others
        switched = (row["rank"] is None) != (was["rank"] is None)
        if switched != (low <= row["starts"] < high):
            return f"another min_starts gives {who} a rank or takes it away wrongly, or fails to"
    return _order_change(None, moved, None, new, dict.fromkeys(new, 0))


def _differs(was, row, rank=True):
    if any(was[key] != row[key] for key in ("points", "starts", "dropped")):
        return f"{row['player']} is not concerned by the change, but has other points, starts or dropped days"
    if rank and (was["rank"] is None) != (row["rank"] is None):
        return f"{row['player']} has the same starts, but gains or loses the rank"
    return None


def _order_change(data, old, changed, new, more_total):
    # 3: ranks go by season points, then first places among the results that count, then the points of all results. Players
    # who shared a rank are now ordered by what the change gave them, and one ahead stays ahead if it gave the other no more
    both = [who for who, row in new.items() if row["rank"] is not None and who in old and old[who]["rank"] is not None]
    if data is None:
        gains = {who: (0, 0, 0) for who in both}
    else:
        before, after = _took_part(data), _took_part(changed)
        gains = {who: (new[who]["points"] - old[who]["points"],
                       _firsts(after[who], new[who]) - _firsts(before[who], old[who]), more_total[who]) for who in both}
    for i, a in enumerate(both):
        for b in both[i + 1:]:
            if old[a]["rank"] > old[b]["rank"]:
                ahead, behind = b, a
            else:
                ahead, behind = a, b
            x, y = gains[ahead], gains[behind]
            now = new[behind]["rank"] - new[ahead]["rank"]  # above 0: still ahead
            if old[a]["rank"] == old[b]["rank"]:
                if x[:2] == y[:2]:
                    if x[2] is None or y[2] is None:
                        continue
                want = (x > y) - (x < y)
                if (now > 0) - (now < 0) != want:
                    return f"{a} and {b} shared a rank, and their order now doesn't fit what changed"
            elif None not in (x[2], y[2]) and all(p >= q for p, q in zip(x, y)) and now <= 0:
                return f"{ahead} was ahead of {behind} and gained no less, but is no longer ahead"
    return None


# ---------------------------------------------------------------- helpers

def _took_part(data):
    """{player: {day: (place, number of players who share it), or None if disqualified}}"""
    parts = {}
    for event in data["events"]:
        shared = Counter(result["place"] for result in event["results"])
        for result in event["results"]:
            place = result["place"]
            parts.setdefault(result["player"], {})[event["day"]] = None if place is None else (place, shared[place])
    return parts


def _firsts(blocks, row):
    return sum(block is not None and block[0] == 1 and day not in row["dropped"] for day, block in blocks.items())


def _listed(data, place):
    return data["points"][place - 1] if place <= len(data["points"]) else 0


def _worth(data, day, block):
    """The points of one added result."""
    if block is None:
        return 0
    first, count = block
    worth = sum(_listed(data, place) for place in range(first, first + count)) // count
    return (worth + 1) // 2 if day <= data["half_until"] else worth


def _runs(event, points):
    """[(first place, points, players)]: neighbouring groups whose places all earn the same."""
    groups = {}
    for result in event["results"]:
        if result["place"] is not None:
            groups.setdefault(result["place"], []).append(result["player"])
    runs = []
    for place, players in sorted(groups.items()):
        earned = {points[p - 1] if p <= len(points) else 0 for p in range(place, place + len(players))}
        value = earned.pop() if len(earned) == 1 else None
        if runs and value is not None and runs[-1][1] == value:
            runs[-1][2].extend(players)
        else:
            runs.append((place, value, list(players)))
    return runs


def _flat_top(event, points):
    runs = _runs(event, points)
    return runs[0][2] if runs and runs[0][1] is not None else []


def _flat_runs(event, points):
    """Runs without the first place."""
    return [(first, players) for first, value, players in _runs(event, points) if first > 1 and value is not None]


def _reorder(event, players, first, rng, winner=None):
    """Gives the players the places from `first` on in a new order, with new ties. A `winner` comes first, alone."""
    players = sorted(players)
    rng.shuffle(players)
    if winner:
        players.sort(key=lambda who: who != winner)
    places, place = {}, first
    for i, who in enumerate(players):
        if rng.random() > 0.3 or (winner and i == 1):
            place = first + i
        places[who] = place
    for result in event["results"]:
        if result["player"] in places:
            result["place"] = places[result["player"]]


def _new_name(names, rng):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 6)))
        if name not in names:
            return name


def _free_day(data, rng, early=False):
    """A day without an event: the cut-off day, one next to it, or one near the events. If `early`, up to the cut-off day."""
    taken = {_number(event["day"]) for event in data["events"]}
    cut = _number(data["half_until"])
    options = [cut, cut, cut + 1, cut - 1]
    rng.shuffle(options)
    ends = [min(taken | {cut}), max(taken | {cut})]
    options = options[:rng.randint(0, 4)] + [rng.randint(ends[0] - 3, ends[1] + 3) for _ in range(5)] + options
    return next((_text(number) for number in options if number not in taken
                 and FIRST <= number <= (cut if early else LAST)), None)


def _number(day):
    return date.fromisoformat(day).toordinal()


def _text(number):
    return (date(2000, 1, 1) + timedelta(days=number - FIRST)).isoformat()
