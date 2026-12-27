"""Properties of the on-call rota. Each comment gives the kind (1, 2 or 3) and the rule of the spec."""
import copy
from datetime import date, datetime, timedelta
from itertools import pairwise

MINUTE, DAY = timedelta(minutes=1), timedelta(days=1)
LOW, HIGH = datetime(2000, 1, 1), datetime(2099, 12, 31, 23, 59)
UNSEEN = object()


# ---- reading inputs and outputs

def _time(text):
    return datetime.fromisoformat(text)


def _text(time):
    return time.isoformat(timespec="minutes")


def _minutes(start, end):
    return (end - start) // MINUTE


def _turn(data, number):
    """Start and end of a turn, numbered from 0."""
    length = data["turn_days"] * DAY
    start = _time(f"{data['first_day']}T{data['handover']}") + number * length
    return start, start + length


def _touched(data, day):
    """The turns, numbered from 0, that a date has a part of."""
    start = datetime(day.year, day.month, day.day)
    first, length = _turn(data, 0)[0], data["turn_days"] * DAY
    low, high = (start - first) // length, (start + DAY - MINUTE - first) // length
    return range(max(low, 0), min(high, data["turns"] - 1) + 1)


def _off_turns(data):
    """{(person, turn)}: turns that touch a day off of the person."""
    return {(off["person"], turn) for off in data["days_off"] for turn in _touched(data, date.fromisoformat(off["date"]))}


def _report(data):
    return _time(data["report"]["start"]), _time(data["report"]["end"])


def _without(pieces, covers):
    """The parts of `pieces` that lie outside `covers`."""
    for cover in covers:
        a, b = _time(cover["start"]), _time(cover["end"])
        pieces = [(s, e) for start, end in pieces for s, e in ((start, min(end, a)), (max(start, b), end)) if s < e]
    return pieces


def _open(data, turn):
    """The reported parts of a turn during which there is no cover."""
    (start, end), (low, high) = _turn(data, turn), _report(data)
    start, end = max(start, low), min(end, high)
    return _without([(start, end)], data["covers"]) if start < end else []


def _line(output):
    return [(_time(s["start"]), _time(s["end"]), s["person"]) for s in output["stretches"]]


def _clip(line, start, end):
    return [(max(s, start), min(e, end), who) for s, e, who in line if max(s, start) < min(e, end)]


def _joined(line):
    result = []
    for s, e, who in line:
        if result and result[-1][2] == who and result[-1][1] == s:
            result[-1] = (result[-1][0], e, who)
        else:
            result.append((s, e, who))
    return result


def _painted(line, start, end, person):
    before = [(s, min(e, start), who) for s, e, who in line if s < start]
    after = [(max(s, end), e, who) for s, e, who in line if e > end]
    return _joined([*before, (start, end, person), *after])


def _seen(data, line, turn):
    """Who the output shows in a turn outside covers, or UNSEEN."""
    for start, _ in _open(data, turn):
        for s, e, who in line:
            if s <= start < e:
                return who
    return UNSEEN


def _points(output):
    return {row["person"]: row["points"] for row in output["points"]}


# ---- one output

def check(data, output):
    return _shape(data, output) or _edges(data, output) or _on_duty(data, output) or _bounds(data, output)


def _shape(data, output):
    # Kind 1. Output: exactly the keys shown, stretches in order, everyone in `people` once in points, integers.
    if type(output) is not dict or output.keys() != {"stretches", "points"}:
        return "not an object with the keys stretches and points"
    stretches, points = output["stretches"], output["points"]
    if type(stretches) is not list or not stretches or type(points) is not list:
        return "stretches and points must be lists, and stretches not empty"
    for row in stretches:
        if type(row) is not dict or row.keys() != {"start", "end", "person"}:
            return "a stretch has the wrong keys"
        if row["person"] is not None and row["person"] not in data["people"]:
            return "a stretch names somebody who isn't in people"
        for key in ("start", "end"):
            if type(row[key]) is not str or _text(_time(row[key])) != row[key]:
                return "a time has the wrong form"
    for row in points:
        if type(row) is not dict or row.keys() != {"person", "points"}:
            return "a points entry has the wrong keys"
        if type(row["points"]) is not int or row["points"] < 0:
            return "points must be whole numbers from 0"
    place = {person: i for i, person in enumerate(data["people"])}
    if len(points) != len(place) or {row["person"] for row in points} != place.keys():
        return "points must have one entry for each of the people"
    # Kind 1. Output: the most points first, equal points in the order of `people`.
    order = [(-row["points"], place[row["person"]]) for row in points]
    if order != sorted(order):
        return "points are in the wrong order"
    return None


def _edges(data, output):
    # Kind 2. Output: the stretches cover the whole reported time, without gaps or overlaps.
    line = _line(output)
    if (line[0][0], line[-1][1]) != _report(data) or any(s >= e for s, e, _ in line):
        return "the stretches don't cover the report"
    if any(a[1] != b[0] for a, b in pairwise(line)):
        return "the stretches have a gap or an overlap"
    # Kind 1. Stretches: a stretch runs on if the person stays the same.
    if any(a[2] == b[2] for a, b in pairwise(line)):
        return "two stretches in a row have the same person"
    # Kind 1. Turns, Covers: the person changes only where a turn or a cover starts or ends.
    first, length = _turn(data, 0)[0], data["turn_days"] * DAY
    edges = {_time(cover[key]) for cover in data["covers"] for key in ("start", "end")}
    if any(s not in edges and (s - first) % length for s, _, _ in line[1:]):
        return "a stretch starts where no turn or cover starts or ends"
    return None


def _on_duty(data, output):
    line, off = _line(output), _off_turns(data)
    own = {person: [c for c in data["covers"] if c["person"] == person] for person in data["people"]}
    # Kind 1. Covers: during a cover somebody is on call, also if the turn is vacant.
    for s, e, who in line:
        if who is None and any(_time(c["start"]) < e and s < _time(c["end"]) for c in data["covers"]):
            return "nobody is on call during a cover"
    # Kind 1. Planning, Swaps: nobody has a turn that touches their day off, so there they are on call only in their covers.
    for person, turn in off:
        for s, e, who in _clip(line, *_turn(data, turn)):
            if who == person and _without([(s, e)], own[person]):
                return f"{person} has turn {turn + 1} in spite of a day off"
    before = UNSEEN
    first = _turn(data, 0)[0]
    length = data["turn_days"] * DAY
    low, high = _report(data)
    for turn in range((low - first) // length, (high - MINUTE - first) // length + 1):
        # Kind 1. Turns, Covers: outside covers, one turn has one holder.
        holders = {who for start, end in _open(data, turn) for _, _, who in _clip(line, start, end)}
        if len(holders) > 1:
            return f"turn {turn + 1} has two holders"
        # Kind 1. Planning: without swaps nobody has two turns in a row.
        now = holders.pop() if holders else UNSEEN
        if not data["swaps"] and now is not UNSEEN and now is not None and now == before:
            return f"{now} is planned for two turns in a row"
        before = now
    return None


def _bounds(data, output):
    # Kind 1. Points: an hour gives one or two points, and each stretch is rounded up, by less than one point.
    points, line = _points(output), _line(output)
    for person in data["people"]:
        own = [_minutes(s, e) for s, e, who in line if who == person]
        if points[person] < len(own) or points[person] * 60 < sum(own):
            return f"{person} has too few points"
        if points[person] * 60 > 2 * sum(own) + 59 * len(own):
            return f"{person} has too many points"
    return None


# ---- changed inputs

def changes(data, rng):
    main = [_reordered(data, rng) or _late_start(data, rng), _cover(data, rng), _swap(data, rng)]
    rest = [make(data, rng) for make in rng.sample((_same, _moved, _late_start, _tail, _day_off, _trim, _trim), 3)]
    made = [change for change in [*main, *rest[:2]] if change]
    if len(made) < 5 and rest[2]:
        made.append(rest[2])
    rng.shuffle(made)
    return made


def _same(data, rng):
    new = copy.deepcopy(data)
    low, high = _report(data)
    if rng.random() < 0.5:
        new["turns"] = min(60, data["turns"] + rng.randint(1, 3))
        if _turn(new, new["turns"])[0] > HIGH:
            new["turns"] = data["turns"]
    new["swaps"] = [swap[::-1] if rng.random() < 0.7 else swap for swap in new["swaps"]]
    first, end = _turn(new, 0)[0], _turn(new, new["turns"])[0]
    known = {(off["person"], off["date"]) for off in data["days_off"]}
    for person in data["people"]:
        after = end.date() if end.time() == datetime.min.time() else end.date() + DAY
        day = rng.choice((first.date() - DAY, after))
        if rng.random() < 0.6 and len(known) < 200 and 2000 <= day.year <= 2099 and (person, day.isoformat()) not in known:
            known.add((person, day.isoformat()))
            new["days_off"].append({"person": person, "date": day.isoformat()})
    rng.shuffle(new["days_off"])
    if new["covers"] and len(new["covers"]) < 20:
        i = rng.randrange(len(new["covers"]))
        cover = new["covers"][i]
        a, b = _time(cover["start"]), _time(cover["end"])
        s, e = sorted(rng.sample(range(_minutes(a, b) + 1), 2))
        inside = {"person": rng.choice(data["people"]), "start": _text(a + s * MINUTE), "end": _text(a + e * MINUTE)}
        new["covers"].insert(rng.randint(0, i), inside)
    if len(new["covers"]) < 20:
        size = rng.randint(1, 3000) * MINUTE
        a, b = rng.choice(((low - size, low), (high, high + size)))
        if LOW <= a and b <= HIGH:
            new["covers"].append({"person": rng.choice(data["people"]), "start": _text(a), "end": _text(b)})
    return "same", new


def _moved(data, rng):
    names = data["people"][:]
    while names == data["people"]:
        rng.shuffle(names)
    names = dict(zip(data["people"], names))
    times = [_time(p[key]) for p in [*data["covers"], data["report"]] for key in ("start", "end")]
    times += [_time(off["date"]) for off in data["days_off"]] + [_turn(data, 0)[0], _turn(data, data["turns"])[0]]
    weeks = [w for w in (rng.randint(-60, 60) for _ in range(8))
             if LOW - min(times) <= w * 7 * DAY <= HIGH - DAY - max(times)]
    shift = (weeks[0] if weeks else 0) * 7 * DAY
    new = copy.deepcopy(data)
    new["people"] = [names[person] for person in data["people"]]
    new["first_day"] = (date.fromisoformat(data["first_day"]) + shift).isoformat()
    for off in new["days_off"]:
        off["person"], off["date"] = names[off["person"]], (date.fromisoformat(off["date"]) + shift).isoformat()
    for period in [*new["covers"], new["report"]]:
        period["start"], period["end"] = _text(_time(period["start"]) + shift), _text(_time(period["end"]) + shift)
    for cover in new["covers"]:
        cover["person"] = names[cover["person"]]
    return "moved", new


def _earlier(data, count):
    """`data` with `count` more turns in front of the first one, or None if that isn't allowed."""
    day = date.fromisoformat(data["first_day"])
    if data["turns"] + count > 60 or (day - date(2000, 1, 1)).days < count * data["turn_days"]:
        return None
    new = copy.deepcopy(data)
    new["first_day"] = (day - count * data["turn_days"] * DAY).isoformat()
    new["turns"] += count
    new["swaps"] = [[a + count, b + count] for a, b in data["swaps"]]
    return new


def _late_start(data, rng):
    count = rng.choice((1, 1, 2, 3))
    new = _earlier(data, count)
    if new is None:
        return None
    known = {(off["person"], off["date"]) for off in data["days_off"]}
    for turn in range(count):
        day = _turn(new, turn)[0].date().isoformat()
        new["days_off"] += [{"person": p, "date": day} for p in data["people"] if (p, day) not in known]
    return ("late_start", new) if len(new["days_off"]) <= 200 else None


def _inner_day(data, turn):
    """A date that touches this turn and no other, or None."""
    start = _turn(data, turn)[0]
    if data["handover"] == "00:00":
        return start.date()
    return start.date() + DAY if data["turn_days"] > 1 else None


def _reordered(data, rng):
    people = data["people"]
    new = _earlier(data, len(people) + 1)
    if new is None or _inner_day(new, 0) is None:
        return None
    if any(new["first_day"] <= off["date"] < data["first_day"] for off in data["days_off"]):
        return None
    for turn, free in enumerate([*people, None]):
        day = _inner_day(new, turn).isoformat()
        new["days_off"] += [{"person": person, "date": day} for person in people if person != free]
    rng.shuffle(new["people"])
    return ("reordered", new) if len(new["days_off"]) <= 200 else None


def _tail(data, rng):
    new = copy.deepcopy(data)
    new["turns"] += 3
    if new["turns"] > 60 or _turn(new, new["turns"])[0] > HIGH or _inner_day(new, 0) is None:
        return None
    if any(turn >= data["turns"] for _, turn in _off_turns(new)):
        return None
    free = rng.choice(data["people"])
    for turn in range(data["turns"], new["turns"]):
        day = _inner_day(new, turn).isoformat()
        new["days_off"] += [{"person": person, "date": day} for person in data["people"] if person != free]
    new["report"]["end"] = _text(_turn(new, new["turns"])[0])
    return ("tail " + free, new) if len(new["days_off"]) <= 200 else None


def _cover(data, rng):
    if len(data["covers"]) >= 20:
        return None
    low, high = _report(data)
    total = _minutes(low, high)
    size = rng.choice((rng.randint(1, 40), rng.randint(1, 40), 60 * rng.randint(1, 5), rng.randint(1, 900)))
    a = rng.randrange(total)
    inside = [c for c in data["covers"] if _time(c["start"]) < high and low < _time(c["end"])]
    person = rng.choice(data["people"])
    if inside and rng.random() < 0.6:
        cover = rng.choice(inside)
        a = _minutes(low, _time(cover["start"])) + rng.choice((0, 1, -size // 2, rng.randint(0, 60)))
        person = rng.choice([p for p in data["people"] if p != cover["person"]])
    a = min(max(a, 0), total - 1)
    b = min(a + size, total)
    new = copy.deepcopy(data)
    new["covers"].append({"person": person, "start": _text(low + a * MINUTE), "end": _text(low + b * MINUTE)})
    return "cover", new


def _swap(data, rng):
    if data["turns"] < 2 or len(data["swaps"]) >= 20:
        return None
    seen = [turn for turn in range(data["turns"]) if _open(data, turn)]
    pairs = [(a, b) for a in seen for b in seen if a != b]
    near = [(a, b) for a, b in pairs if abs(a - b) <= 3]
    pair = rng.choice(near if near and rng.random() < 0.8 else pairs) if pairs else rng.sample(range(data["turns"]), 2)
    new = copy.deepcopy(data)
    new["swaps"].append([pair[0] + 1, pair[1] + 1])
    return "swap", new


def _day_off(data, rng):
    if data["swaps"] or len(data["days_off"]) >= 200:
        return None
    start, end = _turn(data, rng.randrange(data["turns"]))
    day = rng.choice((start.date(), end.date(), start.date() + rng.randrange(data["turn_days"]) * DAY))
    known = {(off["person"], off["date"]) for off in data["days_off"]}
    able = [person for person in data["people"] if (person, day.isoformat()) not in known]
    if not able or day.year > 2099:
        return None
    new = copy.deepcopy(data)
    new["days_off"].append({"person": rng.choice(able), "date": day.isoformat()})
    return "day_off", new


def _trim(data, rng):
    low, high = _report(data)
    at_end = rng.random() < 0.5
    # The part cut off lies within one date.
    if at_end:
        last = high - MINUTE
        room = _minutes(datetime(last.year, last.month, last.day), high)
    else:
        room = _minutes(low, datetime(low.year, low.month, low.day) + DAY)
    room = min(room, _minutes(low, high) - 1)
    if room < 1:
        return None
    size = rng.choice((room, rng.randint(1, room), 60 * rng.randint(1, max(1, room // 60)), 60))
    size = min(size, room) * MINUTE
    new = copy.deepcopy(data)
    new["report"] = {"start": _text(low), "end": _text(high - size)} if at_end else {"start": _text(low + size), "end": _text(high)}
    return "trim", new


# ---- two outputs

def compare(name, data, output, changed, changed_output):
    kind, _, person = name.partition(" ")
    if kind == "same":
        # Kind 3, no effect. Input: days_off has no order, and a swap is a pair. Planning: turns are planned in order, so
        # turns added at the end change none before them, nor do days off that touch no turn. Covers: the later one holds.
        # Stretches: what lies outside the report plays no part.
        return None if output == changed_output else "a change without effect changed the output"
    if kind == "moved":
        return _compare_moved(data, output, changed, changed_output)
    if kind == "late_start":
        # Kind 3, no effect. Planning: a turn that nobody can take is vacant and the queue stays as it is.
        return None if output == changed_output else "vacant turns before the first one changed the output"
    if kind == "reordered":
        # Kind 3, no effect on who is on call. Planning: whoever takes a turn moves to the back and the others keep their
        # place, so turns that only one person each can take, one after the other, leave the queue in that order.
        if output["stretches"] != changed_output["stretches"] or _points(output) != _points(changed_output):
            return "a queue brought into the same order gave another rota"
        return None
    compare_kind = {"tail": _compare_tail, "cover": _compare_cover, "swap": _compare_swap, "day_off": _compare_day_off,
                    "trim": _compare_trim}[kind]
    return compare_kind(data, output, changed, changed_output, person) or _same_points(data, output, changed_output)


def _same_points(data, output, changed_output):
    # Kind 3. Points: they depend on a person's stretches alone, so the same stretches give the same points.
    old, new = _line(output), _line(changed_output)
    a, b = _points(output), _points(changed_output)
    for person in data["people"]:
        if [s for s in old if s[2] == person] == [s for s in new if s[2] == person] and a[person] != b[person]:
            return f"{person} has the same stretches but other points"
    return None


def _compare_moved(data, output, changed, changed_output):
    # Kind 3, a shift and new names. Points: only the day of the week matters, so whole weeks move the times and nothing
    # else. Names have no meaning of their own.
    names = dict(zip(data["people"], changed["people"])) | {None: None}
    shift = _report(changed)[0] - _report(data)[0]
    if [(s + shift, e + shift, names[who]) for s, e, who in _line(output)] != _line(changed_output):
        return "other names and whole weeks changed the stretches"
    if [(names[row["person"]], row["points"]) for row in output["points"]] != [
            (row["person"], row["points"]) for row in changed_output["points"]]:
        return "other names and whole weeks changed the points"
    return None


def _compare_tail(data, output, changed, changed_output, person):
    # Kind 3, turns added at the end. Planning: turns are planned in order, so the earlier ones stay.
    line, low, high = _line(changed_output), *_report(data)
    if _clip(line, low, high) != _line(output):
        return "turns added at the end changed earlier ones"
    # Kind 3, turns added that only one person is free for. Planning: they can't take the turn after their own, which is
    # then vacant, and they can take the one after a vacant turn.
    holders = [_seen(changed, line, turn) for turn in range(data["turns"], changed["turns"])]
    if any(holder is not UNSEEN and holder not in (person, None) for holder in holders):
        return "somebody has a turn they are not free for"
    if any(UNSEEN not in (a, b) and a == b for a, b in pairwise(holders)):
        return "the only one who is free must have every other turn"
    return None


def _compare_cover(data, output, changed, changed_output, _):
    # Kind 3, a cover added at the end of the list. Covers: during it its person is on call, whatever was there before.
    cover = changed["covers"][-1]
    start, end, person = _time(cover["start"]), _time(cover["end"]), cover["person"]
    old, new = _line(output), _line(changed_output)
    if new != _painted(old, start, end, person):
        return "the last cover doesn't hold, or changed something outside it"
    if (start, end, person) in new and all(who != person or e <= start or s >= end for s, e, who in old):
        # Kind 3, one stretch more. Points: each stretch is rounded up, so it earns at least 1, and an hour at least 1.
        more, size = _points(changed_output)[person] - _points(output)[person], _minutes(start, end)
        if more < 1 or more * 60 < size or more * 60 > 2 * size + 59:
            return "one stretch more earns the wrong number of points"
        # Kind 3, whole hours more on one date. Points: one for each hour, two on a Saturday or Sunday.
        if size % 60 == 0 and start.date() == (end - MINUTE).date():
            if more != size // 60 * (2 if start.weekday() >= 5 else 1):
                return "whole hours more earn the wrong number of points"
    return None


def _compare_swap(data, output, changed, changed_output, _):
    # Kind 3, a swap added at the end of the list. Swaps: it exchanges the people who have the two turns at that moment, or
    # changes nothing if one of them has a day off in the turn they would get. Two turns in a row are allowed.
    a, b = (turn - 1 for turn in changed["swaps"][-1])
    old, new = _line(output), _line(changed_output)
    one, other = _seen(data, old, a), _seen(data, old, b)
    if UNSEEN in (one, other):
        low, high = _report(data)
        rest = [(low, high)]
        for turn in (a, b):
            start, end = _turn(data, turn)
            rest = [(s, e) for x, y in rest for s, e in ((x, min(y, start)), (max(x, end), y)) if s < e]
        if any(_clip(old, s, e) != _clip(new, s, e) for s, e in rest):
            return "a swap changed another turn"
        return None
    off = _off_turns(data)
    if (one, b) not in off and (other, a) not in off:
        for turn, person in ((a, other), (b, one)):
            for start, end in _open(data, turn):
                old = _painted(old, start, end, person)
    return None if new == old else "a swap added at the end has the wrong effect"


def _compare_day_off(data, output, changed, changed_output, _):
    # Only without swaps, so that whoever is on call outside covers is the one the turn was planned for.
    entry = changed["days_off"][-1]
    person, turns = entry["person"], _touched(data, date.fromisoformat(entry["date"]))
    old, new = _line(output), _line(changed_output)
    holders = [_seen(data, old, turn) for turn in turns]
    # Kind 3, no effect. Planning: a turn goes to the nearest one who can take it, so it doesn't matter whether somebody else
    # could have taken it.
    if UNSEEN not in holders and person not in holders:
        return None if output == changed_output else "a day off in other people's turns changed the output"
    # Kind 3. Planning: turns are planned in order, so a day off changes no turn before those it touches.
    start, low = _turn(data, turns[0])[0], _report(data)[0]
    if low < start and _clip(old, low, start) != _clip(new, low, start):
        return "a day off changed an earlier turn"
    # Kind 3. Planning: who is passed over keeps their place. If nobody else is off, the holder was at the front, and so has
    # the first turn after the day off.
    after, off = turns[-1] + 1, _off_turns(data)
    if holders[0] == person and after < data["turns"] and (person, after) not in off:
        if not any((other, turns[0]) in off for other in data["people"]):
            if _seen(changed, new, after) not in (UNSEEN, person):
                return "somebody who was passed over lost their place"
    return None


def _compare_trim(data, output, changed, changed_output, _):
    # Kind 3, a shorter report. Stretches: whatever lies outside it is cut off, and the rest stays.
    low, high = _report(changed)
    old, new = _line(output), _line(changed_output)
    if new != _clip(old, low, high):
        return "a shorter report changed what is left"
    start, end = _report(data)
    start, end = (high, end) if low == start else (start, low)
    size = _minutes(start, end)
    a, b = _points(output), _points(changed_output)
    for person in data["people"]:
        # Kind 3. Points: less time never earns more, and each stretch that is gone had earned at least 1.
        gone = sum(who == person and start <= s and e <= end for s, e, who in old)
        if a[person] - b[person] < gone:
            return f"{person} lost too few points in a shorter report"
    # Kind 3, minutes of one date taken from one stretch. Points: one for each hour, two on a Saturday or Sunday, and
    # rounding moves this by less than one point.
    for s, e, who in old:
        if who is not None and s <= start and end <= e and (s, e) != (start, end):
            lost, counted = a[who] - b[who], size * (2 if start.weekday() >= 5 else 1)
            if not counted - 60 < lost * 60 < counted + 60:
                return f"{who} lost the wrong number of points in a shorter report"
    return None
