"""Properties of a right season table. The kind (1, 2 or 3) and the rule of the spec stand at each."""
from datetime import date, timedelta
from itertools import pairwise

KEYS = {"rank", "player", "points", "starts", "dropped"}
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


# ---- one output ----

def check(data, output):
    """Why this output can't be right, or None."""
    for find in (_shape, _players, _order, _starts, _dropped, _bounds, _first_places, _later_first, _same_listing, _handed_out):
        if reason := find(data, output):
            return reason
    return None


def _shape(data, output):
    # Kind 1. Output: a list of objects with exactly the keys shown, and whole numbers.
    if type(output) is not list:
        return "the output is not a list"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(row["player"]) is not str or type(row["dropped"]) is not list:
            return "player is not a text or dropped is not a list"
        if any(type(row[key]) is not int or row[key] < 0 for key in ("points", "starts")):
            return "points or starts is not a whole number from 0"
        if row["rank"] is not None and type(row["rank"]) is not int:
            return "rank is neither a whole number nor null"
        if any(type(day) is not str for day in row["dropped"]):
            return "a dropped day is not a text"


def _players(data, output):
    # Kind 1. "Every player with at least one result is in the table", one entry per player.
    names = [row["player"] for row in output]
    if len(set(names)) < len(names):
        return "a player is in the table twice"
    if set(names) != set(_histories(data)):
        return "the players of the table are not those of the results"


def _order(data, output):
    # Kind 1. Ranked players first, by rank and by season points; a rank is shared or is the position in the table;
    # players who share a rank, and those without one, in alphabetical order.
    ranked = [row for row in output if row["rank"] is not None]
    rest = output[len(ranked):]
    if any(row["rank"] is not None for row in rest):
        return "a ranked player comes after one who is not ranked"
    if ranked and ranked[0]["rank"] != 1:
        return "the first rank is not 1"
    for position, (one, two) in enumerate(pairwise(ranked), 2):
        if two["rank"] not in (one["rank"], position):
            return "a rank is neither shared nor the position in the table"
        if one["points"] < two["points"]:
            return "a player with fewer points is ranked higher"
        if one["rank"] == two["rank"]:
            if one["points"] != two["points"]:
                return "players with different points share a rank"
            if one["player"] > two["player"]:
                return "players who share a rank are not in alphabetical order"
    if any(one["player"] > two["player"] for one, two in pairwise(rest)):
        return "players who are not ranked are not in alphabetical order"
    # Kind 1. "Players with fewer than min_starts starts are not ranked": the ranked ones have more starts than the others.
    if ranked and rest and min(row["starts"] for row in ranked) <= max(row["starts"] for row in rest):
        return "a player who is not ranked has as many starts as a ranked one"


def _starts(data, output):
    # Kind 2. "Each result is a start": the starts of the table add up to the results of the input.
    if sum(row["starts"] for row in output) != sum(len(event["results"]) for event in data["events"]):
        return "the starts don't add up to the number of results"


def _dropped(data, output):
    histories = _histories(data)
    for row in output:
        history, dropped = histories[row["player"]], row["dropped"]
        # Kind 1. dropped holds days, earliest first, none twice.
        if any(one >= two for one, two in pairwise(dropped)):
            return "the dropped days are not in order"
        # Kind 1. They are days of the player's results, and "a disqualification is never dropped".
        if any(day not in history or history[day] is None for day in dropped):
            return "a dropped day is not one on which the player finished"
        # Kind 1, one bound. At most `best` results count, unless there are more disqualifications than that.
        if row["starts"] - len(dropped) > max(data["best"], _disqualifications(history)):
            return "too many results count"


def _bounds(data, output):
    # Kind 1, one bound. A result earns at most the points listed for its place; a disqualified player gets 0.
    histories = _histories(data)
    for row in output:
        if row["points"] > _listed(data, histories[row["player"]], set(histories[row["player"]]) - set(row["dropped"])):
            return "more points than are listed for the places that count"


def _first_places(data, output):
    # Kind 1. Ranking, 1: of players with equal points the one with more first places among the results that count is
    # higher, so along the table they don't rise, and players who share a rank have equally many.
    histories = _histories(data)
    for one, two in pairwise([row for row in output if row["rank"] is not None]):
        if one["points"] == two["points"]:
            more, fewer = _wins(histories, one), _wins(histories, two)
            if more < fewer:
                return "a player with equal points and fewer first places is higher"
            if one["rank"] == two["rank"] and more != fewer:
                return "players with different numbers of first places share a rank"


def _later_first(data, output):
    # Kind 1. "The one from the later day counts first": a later result with places no worse than an earlier one's is
    # not dropped while the earlier one counts.
    histories = _histories(data)
    for row in output:
        finished = sorted((day, *place) for day, place in histories[row["player"]].items() if place)
        for i, (early, first, last) in enumerate(finished):
            if early not in row["dropped"]:
                for late, other_first, other_last in finished[i + 1:]:
                    if other_first <= first and other_last <= last and late in row["dropped"]:
                        return "a later result that is no worse is dropped before an earlier one"


def _same_listing(data, output):
    # Kind 1. "Between results with equal points, the one from the later day counts first", for two places that are not
    # shared and have the same number in `points`.
    histories, points = _histories(data), data["points"]
    for row in output:
        alone = sorted((day, place[0]) for day, place in histories[row["player"]].items() if place and place[0] == place[1])
        for i, (early, first) in enumerate(alone):
            if early not in row["dropped"]:
                for late, other in alone[i + 1:]:
                    if late in row["dropped"] and _entry(points, first) == _entry(points, other):
                        return "of two places with the same points the later one is dropped"


def _handed_out(data, output):
    # Kind 2. Tied players share the points of their places, so an event hands out the points listed for the places taken,
    # or half of them, but for the rounding. The season points add up to no more, and to no less if nothing is dropped.
    most = least = 0  # both doubled
    for event in data["events"]:
        places = [r["place"] for r in event["results"] if r["place"] is not None]
        pot = sum(data["points"][:len(places)])
        lost = sum(places.count(place) > 1 for place in places)
        early = event["day"] <= data["half_until"]
        most += pot + len(places) if early else 2 * pot
        least += pot - lost if early else 2 * (pot - lost)
    total = 2 * sum(row["points"] for row in output)
    if total > most:
        return "the players have more points than the events hand out"
    if total < least and not any(row["dropped"] for row in output):
        return "nothing is dropped, but the players have fewer points than the events hand out"


# ---- changed inputs ----

def changes(data, rng):
    """(name, changed input) pairs. `data` stays as it is."""
    found = [_retold(data, rng), _disqualified(data, rng), _all_count(data)]
    doubled = _doubled(data)
    found.append(doubled if doubled and rng.random() < 0.75 else _best_by_one(data, rng))
    return [change for change in found if change]


def _retold(data, rng):
    changed = _copy(data)
    events = changed["events"]
    changed["half_until"] = _other_cutoff(data)
    if len(events) < 30 and (day := _free_day(data, rng)):
        events.append({"day": day, "results": []})
    changed["points"] += [0] * rng.randint(0, min(3, 30 - len(changed["points"])))
    days = [date.fromisoformat(day) for day in (changed["half_until"], *(event["day"] for event in events))]
    shift = rng.randint(max(-400, (FIRST - min(days)).days), min(400, (LAST - max(days)).days))
    changed["half_until"] = _moved(changed["half_until"], shift)
    for event in events:
        event["day"] = _moved(event["day"], shift)
        for result in event["results"]:
            result["player"] = _renamed(result["player"])
        rng.shuffle(event["results"])
    rng.shuffle(events)
    return f"retold {shift}", changed


def _disqualified(data, rng):
    names, day = sorted(_histories(data)), _free_day(data, rng)
    if not 1 <= len(names) <= 30 or len(data["events"]) == 30 or data["best"] == 30 or data["min_starts"] == 30 or not day:
        return None
    changed = _copy(data)
    changed["events"].insert(rng.randint(0, len(data["events"])),
                             {"day": day, "results": [{"player": name, "place": None} for name in names]})
    changed["best"] += 1
    changed["min_starts"] += 1
    return "all disqualified once more", changed


def _all_count(data):
    if not data["events"]:
        return None
    changed = _copy(data)
    changed["best"] = 30
    changed["min_starts"] = min(30, data["min_starts"] + 1)
    return "all count", changed


def _best_by_one(data, rng):
    if not data["events"]:
        return None
    step = 1 if data["best"] == 1 else -1 if data["best"] == 30 else rng.choice([-1, 1])
    changed = _copy(data)
    changed["best"] += step
    return "best by one", changed


def _doubled(data):
    if data["points"][0] > 500 or not _only_late(data):
        return None
    changed = _copy(data)
    changed["points"] = [max(0, 2 * value - 1) for value in data["points"]]
    changed["half_until"] = max(data["half_until"], *(event["day"] for event in data["events"]))
    return "doubled and halved", changed


# ---- two outputs ----

def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    before = {row["player"]: row for row in output}
    after = {row["player"]: row for row in changed_output}
    if name.startswith("retold"):
        return _compare_retold(int(name.split()[1]), before, after)
    if name == "all disqualified once more":
        return _compare_disqualified(before, after)
    if name == "all count":
        return _compare_all_count(data, output, changed, before, after)
    if name == "best by one":
        return _compare_best(data, changed, before, after)
    return _compare_doubled(data, before, after)


def _compare_retold(shift, before, after):
    # Kind 3. Nothing but names and days changes: events and results are "in no particular order"; other names and a shift
    # of all days; an event without results; "places beyond the end of the list earn 0", as do the zeros added to it; and
    # half_until moves over days without results ("up to and including").
    for name, row in before.items():
        other = after[_renamed(name)]
        if any(row[key] != other[key] for key in ("rank", "points", "starts")):
            return "the same season in other words has another rank, points or starts"
        if [_moved(day, shift) for day in row["dropped"]] != other["dropped"]:
            return "the same season in other words has other dropped results"


def _compare_disqualified(before, after):
    # Kind 3. One more disqualification for everybody "uses up one of the best results", here the one added to `best`, earns
    # 0 and is a start, here the one added to `min_starts`. So only the starts change, by 1.
    for name, row in before.items():
        if after[name] != {**row, "starts": row["starts"] + 1}:
            return "one more disqualification, with best and min_starts one higher, changes more than the starts"


def _compare_all_count(data, output, changed, before, after):
    # Kind 3. With `best` at its highest nothing is dropped ("or all of them if there are fewer").
    if any(row["dropped"] for row in after.values()):
        return "a result is dropped although best is 30"
    # Kind 3. min_starts one higher: exactly the ranked players who had just enough starts lose their rank.
    if changed["min_starts"] > data["min_starts"]:
        for name, row in before.items():
            left = row["rank"] is not None and after[name]["rank"] is None
            if left != (row["starts"] == data["min_starts"]) or (row["rank"] is None and after[name]["rank"] is not None):
                return "min_starts one higher takes the rank from the wrong players"
    if reason := _more_count(data, before, after):
        return reason
    # Kind 3. Ranking, 2: with nothing dropped, the season points are the points of all results. Of players with equal
    # points and first places in the first table, they don't rise along it, and are equal for a shared rank.
    histories = _histories(data)
    for one, two in pairwise([row for row in output if row["rank"] is not None]):
        if one["points"] == two["points"] and _wins(histories, one) == _wins(histories, two):
            more, fewer = after[one["player"]]["points"], after[two["player"]]["points"]
            if more < fewer:
                return "an equal player with fewer points in all results is higher"
            if one["rank"] == two["rank"] and more != fewer:
                return "players with different points in all results share a rank"


def _compare_best(data, changed, before, after):
    fewer, more = (before, after) if data["best"] < changed["best"] else (after, before)
    for name, row in fewer.items():
        # Kind 3. `best` one higher: at most one more result counts, and those that counted still do.
        if not set(more[name]["dropped"]) <= set(row["dropped"]) or len(row["dropped"]) - len(more[name]["dropped"]) > 1:
            return "best one higher does more than let one more result count"
        # Kind 3. `best` is no part of the ranking's number of starts.
        if (row["rank"] is None) != (more[name]["rank"] is None):
            return "another best changes who is ranked"
    return _more_count(data, fewer, more)


def _more_count(data, fewer, more):
    histories = _histories(data)
    for name, row in fewer.items():
        history, other = histories[name], more[name]
        # Kind 3. A higher `best` leaves the starts as they are.
        if row["starts"] != other["starts"]:
            return "another best changes the starts"
        # Kind 3, bounds. The results added earn from 0 to the points listed for their places.
        gain = other["points"] - row["points"]
        if not 0 <= gain <= _listed(data, history, set(row["dropped"]) - set(other["dropped"])):
            return "the results that count in addition can't earn that many points"
        # Kind 3, a bound. The results "with the most points" count first, so those added don't raise the average.
        finished = len(history) - _disqualifications(history)
        if row["points"] * (finished - len(other["dropped"])) < other["points"] * (finished - len(row["dropped"])):
            return "the results that count in addition are better than those that counted before"


def _compare_doubled(data, before, after):
    # Kind 3. Every number in `points` doubled less 1, and the whole season early: half of that, rounded up, is the old
    # number, for shared places too. A player with late results only keeps points, starts and dropped results.
    for name in _only_late(data):
        if any(before[name][key] != after[name][key] for key in ("points", "starts", "dropped")):
            return "points doubled less 1 and then halved are not the points from before"


# ---- helpers ----

def _histories(data):
    """{player: {day: (first, last place taken up together with those tied), or None if disqualified}}"""
    histories = {}
    for event in data["events"]:
        places = [result["place"] for result in event["results"]]
        for result in event["results"]:
            place = result["place"]
            taken = None if place is None else (place, place + places.count(place) - 1)
            histories.setdefault(result["player"], {})[event["day"]] = taken
    return histories


def _only_late(data):
    """Players without a finish in the early season or a shared place that takes up both points and zeros."""
    return [name for name, history in _histories(data).items() if any(history.values()) and all(
        day > data["half_until"] and (_entry(data["points"], place[0]) > 0) == (_entry(data["points"], place[1]) > 0)
        for day, place in history.items() if place)]


def _disqualifications(history):
    return sum(place is None for place in history.values())


def _wins(histories, row):
    return sum(place is not None and place[0] == 1 and day not in row["dropped"]
               for day, place in histories[row["player"]].items())


def _entry(points, place):
    return points[place - 1] if place <= len(points) else 0


def _listed(data, history, days):
    return sum(_entry(data["points"], history[day][0]) for day in days if history[day])


def _copy(data):
    return {**data, "points": list(data["points"]), "events": [
        {"day": event["day"], "results": [dict(result) for result in event["results"]]} for event in data["events"]]}


def _renamed(name):
    return "".join(chr(ord("a") + ord("z") - ord(letter)) for letter in name)


def _moved(day, shift):
    return (date.fromisoformat(day) + timedelta(days=shift)).isoformat()


def _free_day(data, rng):
    """A day without an event, near the others, or None."""
    taken = {event["day"] for event in data["events"]}
    near = [date.fromisoformat(day) for day in sorted(taken) or [data["half_until"]]]
    low, high = max(FIRST, near[0] - timedelta(days=5)), min(LAST, near[-1] + timedelta(days=5))
    for _ in range(50):
        day = (low + timedelta(days=rng.randint(0, (high - low).days))).isoformat()
        if day not in taken:
            return day
    return None


def _other_cutoff(data):
    """Another half_until with the same events up to and including it, if there is one."""
    cutoff, days = data["half_until"], sorted(event["day"] for event in data["events"])
    early, late = [day for day in days if day <= cutoff], [day for day in days if day > cutoff]
    if early and early[-1] < cutoff:
        return early[-1]
    if late:
        return _moved(late[0], -1)
    return _moved(cutoff, 1) if cutoff < LAST.isoformat() else cutoff
