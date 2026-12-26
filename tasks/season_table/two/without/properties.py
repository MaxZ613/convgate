"""Properties of a season table. Each comment gives the kind (1, 2 or 3) and the rule of the spec."""
import copy
from datetime import date, timedelta

KEYS = {"rank", "player", "points", "starts", "dropped"}
FIRST_DAY, LAST_DAY = date(2000, 1, 1), date(2099, 12, 31)
PER_INPUT = 4


# ---- facts about one output ----

def check(data, output):
    # Kind 1. Output: a list of objects with exactly the keys shown; numbers are integers.
    if type(output) is not list:
        return "not a list"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(row["player"]) is not str or type(row["points"]) is not int or type(row["starts"]) is not int:
            return "a field has the wrong type"
        if row["rank"] is not None and type(row["rank"]) is not int:
            return "a rank is neither an integer nor null"
        if type(row["dropped"]) is not list or any(type(day) is not str for day in row["dropped"]):
            return "dropped is not a list of days"
    # Kind 1. Every player with at least one result is in the table, one entry per player.
    results = _by_player(data)
    if len(output) != len(results) or {row["player"] for row in output} != set(results):
        return "the players are not those of the input, once each"
    # Kind 2. Each result is a start, so the starts add up to the number of results.
    if sum(row["starts"] for row in output) != sum(len(event["results"]) for event in data["events"]):
        return "the starts don't add up to the number of results"
    return _check_order(data, output) or _check_rows(data, output, results) or _check_totals(data, output)


def _check_order(data, output):
    ranked = [row for row in output if row["rank"] is not None]
    unranked = [row for row in output if row["rank"] is None]
    # Kind 1. Ranked players come first; the others follow in alphabetical order.
    if output != ranked + unranked:
        return "a player without a rank comes before one with a rank"
    if [row["player"] for row in unranked] != sorted(row["player"] for row in unranked):
        return "the players without a rank are not in alphabetical order"
    for i, row in enumerate(ranked):
        before = ranked[i - 1] if i else None
        # Kind 1. Players who are equal share a rank, and the ranks after them are skipped.
        if row["rank"] != i + 1 and (before is None or row["rank"] != before["rank"]):
            return "the ranks don't follow 1, 2, 2, 4"
        if before:
            # Kind 1. Ordered by season points, highest first.
            if row["points"] > before["points"]:
                return "a ranked player has more points than the one before"
            # Kind 1. Only players with equal season points share a rank; they are in alphabetical order.
            if row["rank"] == before["rank"] and (row["points"] != before["points"] or row["player"] < before["player"]):
                return "players who share a rank have different points or are not in alphabetical order"
        # Kind 1, a bound. Players with fewer than min_starts starts are not ranked.
        if row["starts"] < data["min_starts"]:
            return "a player with too few starts is ranked"
    # Kind 1. Only the number of starts decides who is ranked, so nobody unranked has as many starts as a ranked player.
    if ranked and unranked and max(r["starts"] for r in unranked) >= min(r["starts"] for r in ranked):
        return "a player without a rank has as many starts as one with a rank"
    return None


def _check_rows(data, output, results):
    for row in output:
        own, dropped = results[row["player"]], row["dropped"]
        # Kind 1. dropped holds days of the player's results, earliest first, no repeats.
        if any(a >= b for a, b in zip(dropped, dropped[1:])):
            return "the dropped days are not earliest first"
        if any(day not in own for day in dropped):
            return "a dropped day is not one of the player's"
        # Kind 1. A disqualification is never dropped.
        if any(own[day] is None for day in dropped):
            return "a disqualification is dropped"
        # Kind 1, a bound. `best` results count, or all of them if there are fewer.
        if len(dropped) > max(0, row["starts"] - data["best"]):
            return "too many results are dropped"
        # Kind 1, a bound. No result earns more than first place does.
        if not 0 <= row["points"] <= (row["starts"] - len(dropped)) * data["points"][0]:
            return "the points are out of bounds"
        # Kind 1. The results with the most points count, the later first between equal ones: a later result that
        # took up places at least as good is not dropped while the earlier one counts.
        for day in dropped:
            for other, places in own.items():
                if other < day and other not in dropped and places and all(a <= b for a, b in zip(own[day], places)):
                    return "a result is dropped although an earlier one that is no better counts"
    return None


def _check_totals(data, output):
    # Kind 2. The points of the places taken up in an event are handed out, less what rounding down a shared place
    # loses; in the early season half of them, rounded up. Twice the totals, to stay with whole numbers.
    most = least = 0
    for event in data["events"]:
        places = [r["place"] for r in event["results"] if r["place"] is not None]
        pot, lost = sum(data["points"][: len(places)]), len(places) - len(set(places))
        if event["day"] <= data["half_until"]:
            most, least = most + pot + len(places), least + pot - lost
        else:
            most, least = most + 2 * pot, least + 2 * (pot - lost)
    total = 2 * sum(row["points"] for row in output)
    if total > most:
        return "the table has more points than the events hand out"
    if total < least and not any(row["dropped"] for row in output):
        return "nothing is dropped, but the table has fewer points than the events hand out"
    return None


def _by_player(data):
    """{player: {day: (first, last) place taken up together with those tied, or None if disqualified}}"""
    players = {}
    for event in data["events"]:
        places = [r["place"] for r in event["results"]]
        for r in event["results"]:
            place = r["place"]
            span = None if place is None else (place, place + places.count(place) - 1)
            players.setdefault(r["player"], {})[event["day"]] = span
    return players


# ---- changed inputs ----

def changes(data, rng):
    makers = [("same", _same), ("finale", _finale), ("extra", _extra), ("room", _room), ("firsts", _firsts), ("copy", _copy)]
    rng.shuffle(makers)
    made = []
    for name, make in makers:
        changed = make(copy.deepcopy(data), rng)
        if changed is not None:
            made.append((name, changed))
        if len(made) == PER_INPUT:
            break
    return made


def _same(data, rng):
    """Another order, other names, all days shifted, zeros after the points, the cut-off moved between two events, and
    sometimes an empty event or another min_starts."""
    players = _by_player(data)
    names = sorted(players)
    rename = dict(zip(names, reversed(names)))
    for event in data["events"]:
        for r in event["results"]:
            r["player"] = rename[r["player"]]
        rng.shuffle(event["results"])
    data["points"] += [0] * min(30 - len(data["points"]), rng.randint(1, 6))
    days, cut = sorted(_date(e["day"]) for e in data["events"]), _date(data["half_until"])
    low = max((d for d in days if d <= cut), default=max(FIRST_DAY, _plus(cut, -5)))
    high = min([_plus(d, -1) for d in days if d > cut] + [_plus(cut, 20)])
    cut = low if cut != low else _plus(low, rng.randint(min(1, (high - low).days), (high - low).days))
    if len(days) < 30 and rng.random() < 0.2:
        data["events"].append({"day": _free_day(days, cut, rng).isoformat(), "results": []})
    everything = [cut] + [_date(e["day"]) for e in data["events"]]
    shift = rng.randint(max(-400, (FIRST_DAY - min(everything)).days), min(400, (LAST_DAY - max(everything)).days))
    data["half_until"] = _plus(cut, shift).isoformat()
    for event in data["events"]:
        event["day"] = _plus(_date(event["day"]), shift).isoformat()
    rng.shuffle(data["events"])
    if players and rng.random() < 0.6:
        data["min_starts"] = len(players[rng.choice(names)])
    return data


def _finale(data, rng):
    """A new event with every player, and best and min_starts one higher. Some tie for first place, some tie for the
    place after them, the others are disqualified."""
    names = sorted(_by_player(data))
    if not names or len(names) > 30 or len(data["events"]) >= 30 or data["best"] >= 30 or data["min_starts"] >= 30:
        return None
    rng.shuffle(names)
    first = rng.choice((1, 2, 2, 3, 3, len(names)))
    second = rng.randint(0, 3)
    results = [{"player": name, "place": 1 if i < first else first + 1 if i < first + second else None}
               for i, name in enumerate(names)]
    rng.shuffle(results)
    days, cut = [_date(e["day"]) for e in data["events"]], _date(data["half_until"])
    end = max(days + [cut])
    kind = rng.random()
    if kind < 0.45 and end < LAST_DAY:
        day = _plus(end, 1)
    elif kind < 0.85 and cut not in days:
        day = cut
    else:
        day = _free_day(days, cut, rng)
    data["events"].insert(rng.randint(0, len(days)), {"day": day.isoformat(), "results": results})
    data["best"] += 1
    data["min_starts"] += 1
    return data


def _extra(data, rng):
    """A new event with one or two players; if the first two places earn the same, sometimes two players also trade
    first and second place in another event."""
    names = _alike(data, rng)
    if not names or len(data["events"]) >= 30:
        return None
    if len(names) > 1 and rng.random() < 0.4:
        names = names[:1]
    if len(names) == 1 or rng.random() < 0.3:
        _trade(data, rng, names, False)
    days, cut = [_date(e["day"]) for e in data["events"]], _date(data["half_until"])
    day = _free_day([*days], cut, rng)
    if rng.random() < 0.8:
        day = next((d for d in (_plus(min(days + [cut]), -k) for k in range(1, 4)) if d not in days), day)
    data["events"].insert(rng.randint(0, len(days)), {
        "day": day.isoformat(), "results": [{"player": name, "place": i + 1} for i, name in enumerate(names)]})
    return data


def _room(data, rng):
    """best one higher."""
    if data["best"] >= 30 or not data["events"]:
        return None
    data["best"] += 1
    return data


def _firsts(data, rng):
    """The first two places earn the same: the second becomes tied for first, or trades with the first."""
    return data if _trade(data, rng, _alike(data, rng), True) else None


def _copy(data, rng):
    """A new event with the results of an old one, on the same side of the cut-off."""
    events = [e for e in data["events"] if e["results"]]
    if not events or len(data["events"]) >= 30:
        return None
    event, days, cut = rng.choice(events), {e["day"] for e in data["events"]}, data["half_until"]
    start = _date(event["day"])
    near = [_plus(start, k).isoformat() for k in range(-40, 41)]
    free = [d for d in near if d not in days and (d <= cut) == (event["day"] <= cut)]
    if not free:
        return None
    data["events"].append({"day": rng.choice(free), "results": copy.deepcopy(event["results"])})
    return data


def _trade(data, rng, names, may_tie):
    points = data["points"] + [0]
    if points[0] != points[1]:
        return False
    found = []
    for event in data["events"]:
        places = [r["place"] for r in event["results"]]
        if places.count(1) == 1 and places.count(2) == 1:
            pair = [event["results"][places.index(1)], event["results"][places.index(2)]]
            found.append((sum(r["player"] in names for r in pair) > 0, pair))
    if not found:
        return False
    found = [pair for good, pair in found if good] or [pair for _, pair in found]
    first, second = rng.choice(found)
    second["place"] = 1
    if not may_tie or rng.random() < 0.5:
        first["place"] = 2
    return True


def _alike(data, rng):
    """Two players whose results look most alike, in either order, or any two; fewer if there are fewer."""
    players = _by_player(data)
    names = sorted(players)
    rng.shuffle(names)
    if len(names) < 2 or rng.random() < 0.2:
        return names[:2]
    looks = {n: sorted((day <= data["half_until"], span or (0, 0)) for day, span in players[n].items()) for n in names}
    pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]

    def apart(pair):
        a, b = looks[pair[0]], looks[pair[1]]
        return len(a) + len(b) - 2 * sum(min(a.count(x), b.count(x)) for x in set(a))

    return list(min(pairs, key=apart))


def _date(text):
    return date.fromisoformat(text)


def _plus(day, days):
    """The day so many days later, kept inside the allowed years."""
    return min(LAST_DAY, max(FIRST_DAY, day + timedelta(days=days)))


def _free_day(days, cut, rng):
    """A day without an event, near the others."""
    low, high = _plus(min([*days, cut]), -10), _plus(max([*days, cut]), 40)
    free = [d for d in (low + timedelta(days=k) for k in range(min(400, (high - low).days + 1))) if d not in set(days)]
    return rng.choice(free)


# ---- two outputs ----

def compare(name, data, output, changed, changed_output):
    old = {row["player"]: row for row in output}
    new = {row["player"]: row for row in changed_output}
    return {"same": _compare_same, "finale": _compare_finale, "extra": _compare_extra, "room": _compare_room,
            "firsts": _compare_firsts, "copy": _compare_copy}[name](data, old, changed, new)


def _compare_same(data, old, changed, new):
    names = sorted(old)
    back = dict(zip(reversed(names), names))
    new = {back[name]: row for name, row in new.items()}
    shift = _date(min(e["day"] for e in changed["events"] if e["results"])) - _date(
        min(e["day"] for e in data["events"] if e["results"])) if old else timedelta(0)
    low, high = data["min_starts"], changed["min_starts"]
    for name in names:
        a, b = old[name], new[name]
        # Kind 3. The input is in no particular order, places beyond the list earn 0, an event without results gives
        # nobody anything, and half counts up to and including half_until: only names and days change.
        if (a["points"], a["starts"]) != (b["points"], b["starts"]):
            return "same: points or starts changed"
        if [(_date(day) + shift).isoformat() for day in a["dropped"]] != b["dropped"]:
            return "same: the dropped days changed"
        # Kind 3. Players with fewer than min_starts starts are not ranked: another min_starts moves only those between.
        moved = min(low, high) <= a["starts"] < max(low, high)
        if moved and (a["rank"] is None) == (b["rank"] is None):
            return "same: the new min_starts did not change who is ranked"
        if not moved and (a["rank"] is None) != (b["rank"] is None):
            return "same: a player whose starts are not between the two min_starts got or lost a rank"
        # Kind 3. With the same min_starts nothing about the ranking changes.
        if low == high and a["rank"] != b["rank"]:
            return "same: a rank changed"
    # Kind 3. Who else is ranked does not matter for the order of two players.
    return _order(old, new, {name: (0, 0) for name in names})


def _compare_finale(data, old, changed, new):
    event = _new_event(data, changed)
    early, points, best = event["day"] <= data["half_until"], data["points"], data["best"]
    last = all(e["day"] < event["day"] for e in data["events"])
    players = _by_player(data)
    first = sum(r["place"] == 1 for r in event["results"])
    second = sum(r["place"] is not None for r in event["results"]) - first
    for r in event["results"]:
        a, b, place = old[r["player"]], new[r["player"]], r["place"]
        # Kind 3. The new result is a start, and min_starts rose by one too.
        if b["starts"] != a["starts"] + 1 or (a["rank"] is None) != (b["rank"] is None):
            return "finale: starts or who is ranked is wrong"
        # Kind 3. A disqualification earns 0 and uses up one of the best results, which are one more.
        if place is None:
            if (a["points"], a["dropped"]) != (b["points"], b["dropped"]):
                return "finale: a disqualification that uses up the added result changed points or dropped"
            continue
        # Kind 3. The effect of the added result: the points of the places taken up together, divided by the number of
        # tied players and rounded down; half of that, rounded up, until the cut-off.
        worth = sum(points[:first]) // first if place == 1 else sum(points[first:first + second]) // second
        worth = (worth + 1) // 2 if early else worth
        out = sum(span is None for span in players[r["player"]].values())
        if a["starts"] <= best:
            # Kind 3. All results count, before and after.
            if b["points"] != a["points"] + worth or b["dropped"]:
                return "finale: a player without dropped results did not get exactly the added result"
        elif out > best:
            # Kind 3. Disqualifications still use up all of best, so the added result is dropped.
            if b["points"] != a["points"] or b["dropped"] != sorted(a["dropped"] + [event["day"]]):
                return "finale: disqualifications use up best, but the added result was not just dropped"
        elif last and first == 1 and place == 1 and not early:
            # Kind 3. Nothing earns more than an unshared win on the last day, so the result added to best is that one.
            if b["points"] != a["points"] + worth or b["dropped"] != a["dropped"]:
                return "finale: the added win did not simply count"
        else:
            # Kind 3. One result more counts, and those with the most points do.
            if b["points"] < a["points"] + worth or len(b["dropped"]) != len(a["dropped"]):
                return "finale: the added result or a better one should count"
            if not set(b["dropped"]) <= {*a["dropped"], event["day"]}:
                return "finale: a result that counted is dropped although one more counts"
    # Kind 3. A disqualification changes neither points nor first places, so these players keep their order.
    return _order(old, new, {r["player"]: (0, 0) for r in event["results"] if r["place"] is None})


def _compare_added(data, old, new, event):
    """What holds for any added event with best and min_starts as they were."""
    players, best = _by_player(data), data["best"]
    places = {r["player"]: r["place"] for r in event["results"]}
    for name, a in old.items():
        b = new[name]
        if name not in places:
            # Kind 3. An event without a player has no effect on that player's results.
            if any(a[key] != b[key] for key in ("points", "starts", "dropped")) or (a["rank"] is None) != (b["rank"] is None):
                return "added event: a player who was not in it changed"
            continue
        # Kind 3. Each result is a start.
        if b["starts"] != a["starts"] + 1 or (a["rank"] is not None and b["rank"] is None):
            return "added event: starts or who is ranked is wrong"
        # Kind 3. With best as before, an added result only pushes others out.
        if not set(a["dropped"]) <= set(b["dropped"]):
            return "added event: a dropped result counts again"
        out = sum(span is None for span in players[name].values())
        if places[name] is None:
            # Kind 3. A disqualification uses up one of the best results, if any is left, and earns nothing.
            pushed = a["starts"] >= best and out < best
            if b["points"] > a["points"] or (not pushed and b["points"] != a["points"]):
                return "added event: a disqualification changed the points wrongly"
        else:
            # Kind 3. One result more than before is dropped if best was used up.
            pushed = a["starts"] >= best
            if b["points"] < a["points"]:
                return "added event: one more result lowered the points"
            # Kind 3. A dropped result earns nothing for the season.
            if event["day"] in b["dropped"] and b["points"] != a["points"]:
                return "added event: the added result is dropped, but the points changed"
        if len(b["dropped"]) != len(a["dropped"]) + pushed:
            return "added event: the number of dropped results is wrong"
    return None


def _compare_extra(data, old, changed, new):
    event = _new_event(data, changed)
    if problem := _compare_added(data, old, new, event):
        return problem
    points, day = data["points"] + [0], event["day"]
    change = _first_places(data, old, changed, new)
    for r in event["results"]:
        name = r["player"]
        a, b = old[name], new[name]
        # Kind 3. The added place is not shared: it earns the points listed for it, half rounded up until the cut-off.
        worth = points[r["place"] - 1]
        worth = (worth + 1) // 2 if day <= data["half_until"] else worth
        if a["starts"] < data["best"] and b["points"] != a["points"] + worth:
            return "extra: a player with all results counting did not get exactly the added result"
        if b["points"] > a["points"] + worth:
            return "extra: the points rose by more than the added result"
        # Kind 3. A dropped result adds to the points of all results and to nothing else that decides the ranking.
        if day in b["dropped"] and name in change:
            change[name] = (change[name][0], worth)
        else:
            change.pop(name, None)
    return _order(old, new, change)


def _compare_copy(data, old, changed, new):
    event = _new_event(data, changed)
    if problem := _compare_added(data, old, new, event):
        return problem
    results = _places(event)
    sources = [e["day"] for e in data["events"] if _places(e) == results
               and (e["day"] <= data["half_until"]) == (event["day"] <= data["half_until"])]
    for name, place in results.items():
        for day in sources if place is not None else ():
            # Kind 3. Between results with equal points, the one from the later day counts first.
            early, late = sorted((day, event["day"]))
            if late in new[name]["dropped"] and early not in new[name]["dropped"]:
                return "copy: of two equal results the later one is dropped"
    # Kind 3. The players who were not in the added event keep their order.
    return _order(old, new, {name: (0, 0) for name in old if name not in results})


def _compare_room(data, old, changed, new):
    players, best, top = _by_player(data), data["best"], data["points"][0]
    kept = {}
    for name, a in old.items():
        b = new[name]
        # Kind 3. best has no effect on starts and on who is ranked.
        if a["starts"] != b["starts"] or (a["rank"] is None) != (b["rank"] is None):
            return "room: starts or who is ranked changed"
        out = sum(span is None for span in players[name].values())
        if not a["dropped"] or out > best:
            # Kind 3. Nothing was dropped, or disqualifications still use up all of best: no effect.
            if (a["points"], a["dropped"]) != (b["points"], b["dropped"]):
                return "room: a player whom the higher best can't affect changed"
            kept[name] = (0, 0)
            continue
        # Kind 3. One more of the dropped results counts.
        added = set(a["dropped"]) - set(b["dropped"])
        if len(added) != 1 or len(b["dropped"]) != len(a["dropped"]) - 1:
            return "room: not exactly one more result counts"
        # Kind 3. It earns at most what first place does, half of it rounded up until the cut-off.
        rise = b["points"] - a["points"]
        if not 0 <= rise <= ((top + 1) // 2 if added.pop() <= data["half_until"] else top):
            return "room: the points rose by an impossible amount"
        # Kind 3. The results with the most points counted before, so the new one is not above their average.
        if rise * (best - out) > a["points"] and best > out:
            return "room: the result added is better than those that counted before"
    return _order(old, new, kept)


def _compare_firsts(data, old, changed, new):
    for name, a in old.items():
        b = new[name]
        # Kind 3. The two places earn the same, tied or not, so only the ranking can change.
        if any(a[key] != b[key] for key in ("points", "starts", "dropped")) or (a["rank"] is None) != (b["rank"] is None):
            return "firsts: more than the order changed"
    return _order(old, new, _first_places(data, old, changed, new))


def _first_places(data, old, changed, new):
    """{player: (first places won or lost among the results that count, 0)}, without players where that is open."""
    # Kind 3. First places among the results that count separate players; a shared first place is a first place.
    after, change = {e["day"]: _places(e) for e in changed["events"]}, {name: (0, 0) for name in old}
    for event in data["events"]:
        for name, place in _places(event).items():
            step = (after[event["day"]][name] == 1) - (place == 1)
            dropped = [event["day"] in rows[name]["dropped"] for rows in (old, new)]
            if step and dropped[0] != dropped[1]:
                change.pop(name, None)
            elif step and not dropped[0] and name in change:
                change[name] = (change[name][0] + step, 0)
    return change


def _order(old, new, change):
    # Kind 3. Players with equal season points are separated by first places, then by the points of all results; players
    # who are still equal share a rank. `change` is what each player gained in these two; season points are as before.
    names = [n for n in change if old[n]["rank"] is not None and new[n]["rank"] is not None]
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            before = _sign(old[y]["rank"] - old[x]["rank"])  # 1: x is ahead
            after = _sign(new[y]["rank"] - new[x]["rank"])
            gain = [_sign(a - b) for a, b in zip(change[x], change[y])]
            if before == 0:
                wanted = gain[0] or gain[1]
            elif all(g in (0, before) for g in gain):
                wanted = before
            else:
                continue
            if after != wanted:
                return f"the order of {x} and {y} does not fit the change"
    return None


def _sign(number):
    return (number > 0) - (number < 0)


def _places(event):
    return {r["player"]: r["place"] for r in event["results"]}


def _new_event(data, changed):
    days = {event["day"] for event in data["events"]}
    return next(event for event in changed["events"] if event["day"] not in days)
