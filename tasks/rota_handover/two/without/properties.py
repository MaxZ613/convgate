"""What must hold for any right answer to spec.md, without a reference answer."""
import copy
from datetime import date, datetime, timedelta
from itertools import pairwise

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)
HOUR = timedelta(hours=1)
LOW, HIGH = datetime(2000, 1, 1), datetime(2099, 12, 31, 23, 59)


# ---- reading the input and the output ----

def _time(text):
    return datetime.fromisoformat(text)


def _text(time):
    return time.isoformat(timespec="minutes")


def _span(row):
    return _time(row["start"]), _time(row["end"])


def _period(person, start, end):
    return {"person": person, "start": _text(start), "end": _text(end)}


def _rows(output):
    return [(*_span(row), row["person"]) for row in output["stretches"]]


def _points(output):
    return {row["person"]: row["points"] for row in output["points"]}


def _first(data):
    return _time(f"{data['first_day']}T{data['handover']}")


def _turn_start(data, turn):
    """Turns are numbered from 0 in this file."""
    return _first(data) + turn * data["turn_days"] * DAY


def _touched(data, day):
    """The turns that have a part on this date."""
    offset, length = (date.fromisoformat(day) - date.fromisoformat(data["first_day"])).days, data["turn_days"]
    turns = {offset // length}
    if offset % length == 0 and data["handover"] != "00:00":
        turns.add(offset // length - 1)
    return {turn for turn in turns if 0 <= turn < data["turns"]}


def _away(data):
    """{person: the turns that have a part on one of their days off}"""
    away = {person: set() for person in data["people"]}
    for off in data["days_off"]:
        away[off["person"]] |= _touched(data, off["date"])
    return away


def _open_parts(data):
    """{turn: its reported periods during which there is no cover}, only for turns that have such a period."""
    begin, end = _span(data["report"])
    covers = [_span(cover) for cover in data["covers"]]
    first, length = _first(data), data["turn_days"] * DAY
    parts = {}
    for turn in range((begin - first) // length, min(data["turns"], (end - first) // length + 1)):
        a, b = max(begin, first + turn * length), min(end, first + (turn + 1) * length)
        if a >= b:
            continue
        cuts = sorted({a, b} | {t for cover in covers for t in cover if a < t < b})
        free = [(s, e) for s, e in pairwise(cuts) if not any(c <= s < d for c, d in covers)]
        if free:
            parts[turn] = free
    return parts


def _people_during(rows, start, end):
    return {who for s, e, who in rows if s < end and start < e}


def _holders(data, rows):
    """{turn: who the output shows on call in it while there is no cover}"""
    return {turn: next(iter(_people_during(rows, *parts[0]))) for turn, parts in _open_parts(data).items()}


def _redrawn(rows, periods):
    """The rows after putting each (start, end, person) over them, with neighbours of the same person joined."""
    low, high = rows[0][0], rows[-1][1]
    cuts = {t for s, e, _ in rows for t in (s, e)} | {t for s, e, _ in periods for t in (s, e) if low < t < high}
    result, place = [], 0
    for a, b in pairwise(sorted(cuts)):
        while rows[place][1] <= a:
            place += 1
        who = rows[place][2]
        for s, e, person in periods:
            if s <= a < e:
                who = person
        if result and result[-1][2] == who:
            result[-1] = (result[-1][0], b, who)
        else:
            result.append((a, b, who))
    return result


def _clipped(rows, start, end):
    return [(max(s, start), min(e, end), who) for s, e, who in rows if s < end and start < e]


def _counted(start, end):
    """Minutes, with those on a Saturday or Sunday twice."""
    total, day = (end - start) // MINUTE, start.replace(hour=0, minute=0)
    while day < end:
        if day.weekday() >= 5:
            total += (min(end, day + DAY) - max(start, day)) // MINUTE
        day += DAY
    return total


# ---- one output ----

def check(data, output):
    return _shape(data, output) or _stretch_facts(data, output) or _turn_facts(data, output) or _point_facts(data, output)


def _shape(data, output):
    # Kind 1 (shape). Output: exactly the keys shown, times as YYYY-MM-DDTHH:MM, integer points, names from people or null.
    if type(output) is not dict or set(output) != {"stretches", "points"}:
        return "not an object with the keys stretches and points"
    if type(output["stretches"]) is not list or type(output["points"]) is not list:
        return "stretches and points must be lists"
    for row in output["stretches"]:
        if type(row) is not dict or set(row) != {"start", "end", "person"}:
            return "a stretch has the wrong keys"
        if any(type(row[key]) is not str or _text(_time(row[key])) != row[key] for key in ("start", "end")):
            return "a time is not written as YYYY-MM-DDTHH:MM"
        if row["person"] is not None and row["person"] not in data["people"]:
            return "a stretch has an unknown person"
    for row in output["points"]:
        if type(row) is not dict or set(row) != {"person", "points"} or type(row["points"]) is not int:
            return "an entry of points has the wrong keys or no integer"
    # Kind 1 (length, no repeats). Output: points has one entry for everyone in people.
    if sorted(str(row["person"]) for row in output["points"]) != sorted(data["people"]):
        return "points does not have one entry for each person"
    return None


def _stretch_facts(data, output):
    rows = _rows(output)
    begin, end = _span(data["report"])
    # Kind 2. Output: stretches covers the whole reported time, earliest first.
    if not rows or rows[0][0] != begin or rows[-1][1] != end or any(a[1] != b[0] for a, b in pairwise(rows)):
        return "the stretches do not cover the reported time one after the other"
    if any(s >= e for s, e, _ in rows):
        return "a stretch is empty"
    # Kind 1 (no repeats). Stretches: a stretch runs on if the person stays the same.
    if any(a[2] == b[2] for a, b in pairwise(rows)):
        return "two stretches in a row have the same person"
    # Kind 1 (times that occur in the input). Turns, Covers: who is on call changes only with a turn or a cover.
    cover_times = {t for cover in data["covers"] for t in _span(cover)}
    for start, _, _ in rows[1:]:
        if start not in cover_times and (start - _first(data)) % (data["turn_days"] * DAY):
            return f"no turn or cover starts or ends at {start}"
    return None


def _turn_facts(data, output):
    rows, parts, away = _rows(output), _open_parts(data), _away(data)
    # Kind 1 (against the input). Turns, Swaps: a turn belongs to one person or nobody in all of its time without a cover.
    for turn, periods in parts.items():
        if len(set().union(*(_people_during(rows, *period) for period in periods))) != 1:
            return f"turn {turn + 1} has several people outside covers"
    holders = _holders(data, rows)
    # Kind 1 (against the input). Planning, Swaps: nobody gets a turn that has a part on one of their days off.
    for turn, person in holders.items():
        if person is not None and turn in away[person]:
            return f"{person} has turn {turn + 1} in spite of a day off"
    if not data["swaps"]:
        for turn, person in holders.items():
            # Kind 1 (no repeats). Planning: the turn before was not planned for the same person.
            if person is not None and holders.get(turn - 1) == person:
                return f"{person} is planned for turns {turn} and {turn + 1}"
            # Kind 1 (bound). Planning: at most one free person is ruled out by the turn before, so two free ones suffice.
            if person is None and sum(turn not in turns for turns in away.values()) >= 2:
                return f"turn {turn + 1} is vacant though two people are free"
    return None


def _point_facts(data, output):
    rows, points = _rows(output), _points(output)
    # Kind 1 (order). Output: the most points first, equal points in the order of people.
    place = {person: i for i, person in enumerate(data["people"])}
    order = [(-row["points"], place[row["person"]]) for row in output["points"]]
    if order != sorted(order):
        return "points are in the wrong order"
    # Kind 1 (bounds). Points: an hour gives one or two points, and a stretch is rounded up by less than one.
    for person in data["people"]:
        own = [e - s for s, e, who in rows if who == person]
        time = sum(own, timedelta())
        if not time <= points[person] * HOUR <= 2 * time + len(own) * 59 * MINUTE:
            return f"{person} can't have {points[person]} points"
    # Kind 2 (total between input and output). Points: all counted time that is not vacant is shared out among the people,
    # and each stretch adds less than a point by rounding.
    if len({who for _, _, who in rows} - {None}) >= 2:
        counted = _counted(*_span(data["report"])) - sum(_counted(s, e) for s, e, who in rows if who is None)
        stretches = sum(who is not None for _, _, who in rows)
        if not counted <= 60 * sum(points.values()) <= counted + 59 * stretches:
            return "the points of all people together do not fit the counted time"
    return None


# ---- changed inputs ----

def changes(data, rng):
    made = [("same answer", _same_answer(data, rng))]
    plan = [("day off added", _day_off_added), ("swap added", _swap_added)]
    if rng.random() < 0.35:
        plan.reverse()
    rest = [("cover added", _cover_added), ("moved", _moved), ("shorter report", _shorter_report)]
    first = rng.choices(range(3), (6, 3, 1))[0]
    rest.insert(0, rest.pop(first))
    for group in (plan, rest):
        for name, make in group:
            changed = make(data, rng)
            if changed is not None:
                made.append((name, changed))
                break
    return made


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _same_people_same_points(rows, points, changed_rows, changed_points):
    # Kind 3. Points: a person's points are the sum over their stretches, so they stay if none of these changed.
    for person in points:
        if [r for r in rows if r[2] == person] == [r for r in changed_rows if r[2] == person]:
            if points[person] != changed_points[person]:
                return f"the points of {person} changed though their stretches did not"
    return None


# -- changes without any effect on the answer --

def _same_answer(data, rng):
    new = copy.deepcopy(data)
    if rng.random() < 0.8:
        kind = rng.random()
        if kind < 0.25:
            _vacant_turn_first(new, rng)
        elif kind < 0.5:
            if _vacant_turn_first(new, rng):
                _taken_turn_first(new, rng)
        else:
            if not _taken_turn_first(new, rng) and _vacant_turn_first(new, rng):
                _taken_turn_first(new, rng)
    for step, chance in ((_turns_at_the_end, 0.3), (_person_always_away, 0.25), (_swaps_rewritten, 0.8),
                         (_covers_rewritten, 0.8), (_days_off_rewritten, 0.8)):
        if rng.random() < chance:
            step(new, rng)
    # Kind 3 (a new order). Input: days_off is in no particular order.
    rng.shuffle(new["days_off"])
    return new


def _turn_put_first(new, days_off):
    """Makes the rota start one turn earlier. Days off before the old start touched no turn and are left out."""
    kept = [off for off in new["days_off"] if off["date"] >= new["first_day"]]
    new["first_day"] = (date.fromisoformat(new["first_day"]) - new["turn_days"] * DAY).isoformat()
    new["days_off"] = kept + [{"person": person, "date": _day(new, offset)} for person, offset in days_off]
    new["turns"] += 1
    new["swaps"] = [[a + 1, b + 1] for a, b in new["swaps"]]


def _day(data, offset):
    return (date.fromisoformat(data["first_day"]) + offset * DAY).isoformat()


def _room_for_first_turn(new, days_off):
    return (new["turns"] < 60 and len(new["days_off"]) + days_off <= 200
            and _time(new["first_day"]) - new["turn_days"] * DAY >= LOW)


def _vacant_turn_first(new, rng):
    # Kind 3 (a turn added that must have no effect). Planning: a turn that nobody can take is vacant, the queue stays as it
    # is, and the turn after it has nobody planned before it.
    if not _room_for_first_turn(new, len(new["people"])):
        return False
    length = new["turn_days"]
    _turn_put_first(new, [(person, rng.randrange(1, length) if length > 1 else 0) for person in new["people"]])
    return True


def _taken_turn_first(new, rng):
    # Kind 3 (a turn added whose whole effect the spec states). Planning: the person nearest the front who can take it moves to
    # the back, and those passed over keep their place. After it the queue is the old one.
    people = new["people"]
    last, away = people[-1], _away(new)
    if not _room_for_first_turn(new, len(people)):
        return False
    if new["handover"] != "00:00" and {"person": last, "date": new["first_day"]} in new["days_off"]:
        return False
    vacant = all(0 in turns for turns in away.values())
    if not vacant and all(0 in away[person] for person in people[:-1]):
        return False
    passed = rng.randint(0 if rng.random() < 0.2 else 1, min(3, len(people) - 1))
    _turn_put_first(new, [(person, 0) for person in people[:passed]])
    new["people"] = [*people[:passed], last, *people[passed:-1]]
    return True


def _turns_at_the_end(new, rng):
    # Kind 3 (items added that must have no effect). Planning: turns are planned in order, so later ones change no earlier one.
    more = min(60 - new["turns"], rng.randint(1, 3))
    if _turn_start(new, new["turns"] + more) <= HIGH - DAY:
        new["turns"] += more


def _person_always_away(new, rng):
    # Kind 3 (an item added that must have no effect). Planning: a person who is free for no turn never gets one, and everybody
    # else keeps their place.
    if len(new["people"]) >= 12 or len(new["days_off"]) + new["turns"] > 200:
        return
    if _turn_start(new, new["turns"]) > HIGH - DAY:
        return
    name = next(name for name in ("aa", "ruth", "zz", *(letter * 3 for letter in "abcdefghijkl")) if name not in new["people"])
    new["people"].insert(rng.randint(0, len(new["people"])), name)
    new["days_off"] += [{"person": name, "date": _day(new, turn * new["turn_days"])} for turn in range(new["turns"])]


def _swaps_rewritten(new, rng):
    swaps = new["swaps"]
    # Kind 3 (a new order). Swaps: a swap exchanges two turns, whichever is named first.
    for swap in swaps:
        if rng.random() < 0.5:
            swap.reverse()
    # Kind 3 (a new order). Swaps: swaps that follow each other and share no turn do not touch each other.
    for i in range(len(swaps) - 1):
        if not set(swaps[i]) & set(swaps[i + 1]) and rng.random() < 0.7:
            swaps[i], swaps[i + 1] = swaps[i + 1], swaps[i]
    # Kind 3 (items added that must have no effect). Swaps: the same swap twice in a row gives everybody their turn back.
    if new["turns"] > 1 and len(swaps) <= 18 and rng.random() < 0.6:
        a, b = rng.sample(range(1, new["turns"] + 1), 2)
        place = rng.randint(0, len(swaps))
        swaps[place:place] = [[a, b], rng.choice(([a, b], [b, a]))]


def _covers_rewritten(new, rng):
    covers = new["covers"]
    # Kind 3 (a new order). Covers: the order matters only where covers overlap.
    for i in range(len(covers) - 1):
        (a, b), (c, d) = _span(covers[i]), _span(covers[i + 1])
        if (b <= c or d <= a) and rng.random() < 0.7:
            covers[i], covers[i + 1] = covers[i + 1], covers[i]
    # Kind 3 (an item split in two). Stretches: a stretch runs on through a change of cover if the person stays the same.
    if covers and len(covers) < 20 and rng.random() < 0.7:
        i = rng.randrange(len(covers))
        a, b = _span(covers[i])
        if b - a > MINUTE:
            cut = a + rng.randrange(1, (b - a) // MINUTE) * MINUTE
            parts = [_period(covers[i]["person"], a, cut), _period(covers[i]["person"], cut, b)]
            covers[i:i + 1] = rng.choice((parts, parts[::-1]))
    # Kind 3 (an item added that must have no effect). Covers: where covers overlap, the later one holds.
    if covers and len(covers) < 20 and rng.random() < 0.6:
        i = rng.randrange(len(covers))
        a, b = _span(covers[i])
        minutes = (b - a) // MINUTE
        low = rng.randrange(minutes)
        high = rng.randint(low + 1, minutes)
        covers.insert(rng.randint(0, i), _period(rng.choice(new["people"]), a + low * MINUTE, a + high * MINUTE))
    # Kind 3 (an item added that must have no effect). Stretches: whatever lies outside report plays no part.
    if len(covers) < 20 and rng.random() < 0.5:
        begin, end = _span(new["report"])
        length = rng.choice((1, 45, 600, 3000)) * MINUTE
        a, b = rng.choice(((begin - length, begin), (end, end + length)))
        if LOW <= a and b <= HIGH:
            covers.insert(rng.randint(0, len(covers)), _period(rng.choice(new["people"]), a, b))


def _days_off_rewritten(new, rng):
    # Kind 3 (items replaced by others with the same effect). Planning: a person is free for a turn if no part of it falls on
    # one of their days off, so it does not matter which date of the turn is off, or how many.
    away, length = _away(new), new["turn_days"]
    result = set()
    for person, turns in away.items():
        own = {off["date"] for off in new["days_off"] if off["person"] == person}
        if not own or rng.random() < 0.2:
            result |= {(person, day) for day in own}
            continue
        for turn in sorted(turns):
            days = [_day(new, turn * length + i) for i in range(length + 1)]
            days = [day for day in days if turn in (hit := _touched(new, day)) and hit <= turns and day < "2100"]
            result.add((person, rng.choice(days)))
    # Kind 3 (an item added that must have no effect). Planning: a day off on which no turn has a part.
    if rng.random() < 0.6:
        day = _day(new, rng.choice((-1, new["turns"] * length + (new["handover"] != "00:00"))))
        if "2000" <= day < "2100":
            result.add((rng.choice(new["people"]), day))
    if len(result) <= 200:
        new["days_off"] = [{"person": person, "date": day} for person, day in sorted(result)]


def _compare_same_answer(data, output, changed, changed_output):
    # Kind 3 (no effect), for each change above. Someone added is never on call and has no points.
    if output["stretches"] != changed_output["stretches"]:
        return "the stretches changed though nothing that matters did"
    before, after = _points(output), _points(changed_output)
    if any(after[person] != before.get(person, 0) for person in after):
        return "the points changed though nothing that matters did"
    return None


# -- a day off more --

def _day_off_added(data, rng):
    turns = sorted(_open_parts(data))
    if data["swaps"] or not turns or len(data["days_off"]) >= 200:
        return None
    turn, length, new = rng.choice(turns), data["turn_days"], copy.deepcopy(data)
    offset = turn * length + (rng.choice((0, length)) if rng.random() < 0.5 else rng.randrange(length))
    added = {"person": rng.choice(data["people"]), "date": _day(data, offset)}
    if added in data["days_off"] or added["date"] >= "2100":
        return None
    new["days_off"].append(added)
    return new


def _compare_day_off_added(data, output, changed, changed_output):
    added = changed["days_off"][-1]
    person, rows, changed_rows = added["person"], _rows(output), _rows(changed_output)
    turns = _touched(data, added["date"]) - _away(data)[person]
    holders = _holders(data, rows)
    # Kind 3 (no effect). Planning: a day off changes nothing if the person did not have any of its turns, or was not free anyway.
    if all(turn in holders and holders[turn] != person for turn in turns):
        if output != changed_output:
            return f"a day off of {person} changed the answer though they did not have the turn"
        return None
    # Kind 3. Planning: turns are planned in order, so a day off changes nothing before the first turn that it touches.
    begin, until = _time(data["report"]["start"]), _turn_start(data, min(turns))
    if _clipped(rows, begin, until) != _clipped(changed_rows, begin, until):
        return f"a day off of {person} changed an earlier turn"
    return _same_people_same_points(rows, _points(output), changed_rows, _points(changed_output))


# -- a swap more --

def _swap_added(data, rng):
    turns = sorted(_open_parts(data))
    if len(turns) < 2 or len(data["swaps"]) >= 20:
        return None
    new = copy.deepcopy(data)
    away = set().union(*_away(data).values())
    near = [turn for turn in turns if away & {turn, turn + 1}]
    one = rng.choice(near if near and rng.random() < 0.7 else turns)
    other = rng.choice([turn for turn in turns if turn != one])
    new["swaps"].append(rng.sample((one + 1, other + 1), 2))
    return new


def _compare_swap_added(data, output, changed, changed_output):
    # Kind 3 (an item added whose whole effect the spec states). Swaps: the last swap exchanges the people who have the two
    # turns, vacant ones too, or changes nothing if somebody is not free for the turn they would get.
    rows, changed_rows, away, parts = _rows(output), _rows(changed_output), _away(data), _open_parts(data)
    holders = _holders(data, rows)
    one, other = (turn - 1 for turn in changed["swaps"][-1])
    moves = [(holders[one], other), (holders[other], one)]
    if any(person is not None and turn in away[person] for person, turn in moves):
        moves = []
    expected = _redrawn(rows, [(a, b, person) for person, turn in moves for a, b in parts[turn]])
    if changed_rows != expected:
        return "a swap added at the end did not do just what a swap does"
    return _same_people_same_points(rows, _points(output), changed_rows, _points(changed_output))


# -- a cover more --

def _cover_added(data, rng):
    if len(data["covers"]) >= 20:
        return None
    begin, end = _span(data["report"])
    new, total = copy.deepcopy(data), (end - begin) // MINUTE
    length = min(total, rng.choice((1, 10, 20, 30, 40, 60, 61, 100, 180, 600))) * MINUTE
    kind = rng.random()
    if kind < 0.45:
        midnights = [begin.replace(hour=0, minute=0) + n * DAY for n in range((end - begin) // DAY + 2)]
        weekend = [time for time in midnights if time.weekday() in (0, 5)]
        start = rng.choice(weekend or midnights) - rng.choice((0 * MINUTE, length, length // 2 // MINUTE * MINUTE))
    elif kind < 0.65 and data["covers"]:
        a, b = _span(rng.choice(data["covers"]))
        start = rng.choice((a, b, a - length, a + (b - a) // 2 // MINUTE * MINUTE))
    elif kind < 0.8:
        start = _turn_start(data, rng.randint(0, data["turns"])) - rng.choice((0 * MINUTE, length // 2 // MINUTE * MINUTE))
    else:
        start = begin + rng.randrange(total) * MINUTE
    person = rng.choice(data["people"])
    away = [off for off in data["days_off"] if data["report"]["start"][:10] <= off["date"] <= data["report"]["end"][:10]]
    if away and rng.random() < 0.25:
        off = rng.choice(away)
        person, start = off["person"], _time(off["date"]) + rng.randrange(1440) * MINUTE
    start = min(max(start, begin), end - length)
    new["covers"].append(_period(person, start, start + length))
    return new


def _compare_cover_added(data, output, changed, changed_output):
    # Kind 3 (an item added whose whole effect the spec states). Covers: during the last cover its person is on call, also in a
    # vacant turn and on a day off, and nothing else changes.
    cover = changed["covers"][-1]
    person, (start, end) = cover["person"], _span(cover)
    rows, changed_rows = _rows(output), _rows(changed_output)
    points, changed_points = _points(output), _points(changed_output)
    if changed_rows != _redrawn(rows, [(start, end, person)]):
        return "a cover added at the end did not do just what a cover does"
    # Kind 3 (an item added whose whole effect the spec states). Points: a stretch more, within one date or so short that it
    # can't give more than one point, adds its hours, twice on a Saturday or Sunday, rounded up.
    minutes = (end - start) // MINUTE
    own = [row for row in rows if row[2] == person]
    if [row for row in changed_rows if row[2] == person] == sorted([*own, (start, end, person)]):
        gain = None
        if minutes <= 30:
            gain = 1
        elif (end - MINUTE).date() == start.date():
            gain = (minutes * (2 if start.weekday() >= 5 else 1) + 59) // 60
        if gain is not None and changed_points[person] - points[person] != gain:
            return f"a stretch of {minutes} minutes more did not give {person} {gain} points more"
    return _same_people_same_points(rows, points, changed_rows, changed_points)


# -- everything moved by whole days, with other names --

def _day_kind(report):
    """True if all of the report is on Saturdays and Sundays, False if none is, None if it is mixed."""
    start, end = _span(report)
    if end - start > 5 * DAY:
        return None
    kinds, day = set(), start.replace(hour=0, minute=0)
    while day < end:
        kinds.add(day.weekday() >= 5)
        day += DAY
    return kinds.pop() if len(kinds) == 1 else None


def _moved_report(report, days):
    return {key: _text(_time(value) + days * DAY) for key, value in report.items()}


def _moved(data, rng):
    times = [_time(row[key]) for row in [*data["covers"], data["report"]] for key in ("start", "end")]
    times += [_time(off["date"]) for off in data["days_off"]] + [_time(data["first_day"])]
    low, high = (LOW - min(times)) // -DAY, (HIGH - max(times)) // DAY
    options = [7 * week for week in (-1300, -261, -26, -9, -1, 1, 2, 13, 26, 300, 1500)]
    kind = _day_kind(data["report"])
    if kind is not None:
        inside = [n for n in range(-6, 7) if n and _day_kind(_moved_report(data["report"], n)) is not None]
        other = [n for n in inside if _day_kind(_moved_report(data["report"], n)) != kind]
        options = other or inside or options
    options = [days for days in options if -low <= days <= high]
    if not options:
        return None
    days, new = rng.choice(options), copy.deepcopy(data)
    letters = "abcdefghijklmnopqrstuvwxyz"
    names = dict(zip(data["people"], (letter + rng.choice(("", "o", "ia")) for letter in rng.sample(letters, 12))))
    new["people"] = [names[person] for person in data["people"]]
    new["first_day"] = _day(data, days)
    new["days_off"] = [{"person": names[off["person"]],
                        "date": (date.fromisoformat(off["date"]) + days * DAY).isoformat()} for off in data["days_off"]]
    new["covers"] = [{"person": names[cover["person"]], **_moved_report({k: cover[k] for k in ("start", "end")}, days)}
                     for cover in data["covers"]]
    new["report"] = _moved_report(data["report"], days)
    return new


def _compare_moved(data, output, changed, changed_output):
    # Kind 3 (a shift, new names). Input, Turns, Planning: only the order of people and the distances between dates matter for
    # who is on call, so the stretches move along.
    shift = _first(changed) - _first(data)
    names = {None: None, **dict(zip(data["people"], changed["people"]))}
    rows = _rows(output)
    if _rows(changed_output) != [(s + shift, e + shift, names[who]) for s, e, who in rows]:
        return "the stretches did not move along with the dates and names"
    before, after = _points(output), _points(changed_output)
    kinds = _day_kind(data["report"]), _day_kind(changed["report"])
    for person in data["people"]:
        old, new = before[person], after[names[person]]
        # Kind 3 (a shift). Points: only Saturday and Sunday differ from other days.
        if shift % (7 * DAY) == timedelta() or (None not in kinds and kinds[0] == kinds[1]):
            if old != new:
                return f"the points of {person} changed with a shift that keeps the days of the week alike"
        # Kind 3 (a scale). Points: time on a Saturday or Sunday counts twice, up to the rounding of each stretch.
        elif None not in kinds:
            single, double = (new, old) if kinds[0] else (old, new)
            if not 2 * single - sum(who == person for _, _, who in rows) <= double <= 2 * single:
                return f"the points of {person} did not double between weekdays and weekend"
    return None


# -- a shorter report --

def _shorter_report(data, rng):
    begin, end = _span(data["report"])
    total = (end - begin) // MINUTE
    if total < 2:
        return None
    low, high = rng.randint(0, total // 3), total - rng.randint(0, total // 3)
    if (low, high) == (0, total):
        high -= 1
    new = copy.deepcopy(data)
    new["report"] = {"start": _text(begin + low * MINUTE), "end": _text(begin + high * MINUTE)}
    return new


def _compare_shorter_report(data, output, changed, changed_output):
    # Kind 3 (a cut). Stretches: what lies outside report is cut off, and nothing else changes.
    rows, changed_rows = _rows(output), _rows(changed_output)
    points, changed_points = _points(output), _points(changed_output)
    if changed_rows != _clipped(rows, *_span(changed["report"])):
        return "a shorter report did not just cut off the stretches"
    # Kind 3 (a cut). Points: less time never gives more points.
    if any(changed_points[person] > points[person] for person in points):
        return "somebody has more points in a shorter report"
    return _same_people_same_points(rows, points, changed_rows, changed_points)


COMPARE = {
    "same answer": _compare_same_answer,
    "day off added": _compare_day_off_added,
    "swap added": _compare_swap_added,
    "cover added": _compare_cover_added,
    "moved": _compare_moved,
    "shorter report": _compare_shorter_report,
}
