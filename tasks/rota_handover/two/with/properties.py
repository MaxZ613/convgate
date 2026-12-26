"""Properties of the on-call rota that need no reference answer.

Kinds: 1 = a fact about the output, 2 = a conserved total, 3 = the known effect of a change to the input.
"""
import copy
import re
from datetime import datetime, timedelta

DAY, MINUTE = timedelta(days=1), timedelta(minutes=1)


def check(data, output):
    if type(output) is not dict or set(output) != {"stretches", "points"}:
        return "not an object with the keys stretches and points"
    return _shape(data, output) or _points(data, output) or _turns(data, output)


def _shape(data, output):
    # Kind 1. Output: the keys and types shown, names from `people`, times as YYYY-MM-DDTHH:MM.
    rows = output["stretches"]
    if type(rows) is not list or not rows:
        return "stretches is not a list with entries"
    for row in rows:
        if type(row) is not dict or set(row) != {"start", "end", "person"}:
            return "a stretch has the wrong keys"
        if row["person"] is not None and row["person"] not in data["people"]:
            return "a stretch has an unknown person"
        for key in ("start", "end"):
            if type(row[key]) is not str or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", row[key]):
                return "a stretch has a malformed time"
        if _time(row["start"]) >= _time(row["end"]):
            return "a stretch does not start before it ends"
    # Kind 1. Output: `stretches` covers the whole reported time, earliest first.
    if rows[0]["start"] != data["report"]["start"] or rows[-1]["end"] != data["report"]["end"]:
        return "the stretches do not begin and end with the report"
    for one, other in zip(rows, rows[1:]):
        if one["end"] != other["start"]:
            return "a stretch does not start where the one before it ends"
        # Kind 1. Stretches: a stretch runs on if the person stays the same.
        if one["person"] == other["person"]:
            return "two stretches in a row have the same person"
    return None


def _points(data, output):
    rows, people = output["points"], data["people"]
    # Kind 1. Output: one entry for everyone in `people`, with integer points.
    if type(rows) is not list or len(rows) != len(people):
        return "points does not have one entry for each person"
    for row in rows:
        if type(row) is not dict or set(row) != {"person", "points"}:
            return "an entry of points has the wrong keys"
        if type(row["points"]) is not int or row["points"] < 0:
            return "points are not a whole number"
    if {row["person"] for row in rows} != set(people):
        return "points does not name each person once"
    # Kind 1. Output: the most points first, equal points in the order of `people`.
    keys = [(-row["points"], people.index(row["person"])) for row in rows]
    if keys != sorted(keys):
        return "points are in the wrong order"
    started = dict.fromkeys(people, 0)
    for start, end, person in _segments(output):
        if person is not None:
            started[person] += -((start - end) // timedelta(hours=1))
    for row in rows:
        hours = started[row["person"]]
        # Kind 1. Points: only time on call earns points.
        if not hours and row["points"]:
            return "somebody who is never on call has points"
        # Kind 1, bounds. Points: each stretch is rounded up, and an hour counts at least once and at most twice.
        if row["points"] < hours:
            return "fewer points than hours begun"
        if row["points"] > 2 * hours:
            return "more points than twice the hours begun"
    return None


def _turns(data, output):
    swapped = {turn - 1 for swap in data["swaps"] for turn in swap}
    before = None  # who holds the turn before, if that is to be seen and no swap names it
    seen = _holders(data, output)
    for turn in range(data["turns"]):
        holders = seen.get(turn, set())
        # Kind 1. Turns, Covers: outside covers a turn has one holder from its start to its end.
        if len(holders) > 1:
            return f"turn {turn + 1} has two holders outside covers"
        holder = next(iter(holders), None)
        # Kind 1. Planning, Swaps: nobody gets a turn for which they are not free.
        if holder is not None and not _free(data, holder, turn):
            return f"the holder of turn {turn + 1} is not free for it"
        if turn in swapped:
            before = None
            continue
        # Kind 1. Planning: no two turns in a row are planned for the same person.
        if holder is not None and holder == before:
            return f"turns {turn} and {turn + 1} are planned for the same person"
        # Kind 1. Planning: a turn is vacant only if nobody can take it, and only one person can have had the turn before.
        if holders == {None} and sum(_free(data, person, turn) for person in data["people"]) > 1:
            return f"turn {turn + 1} is vacant though two people are free for it"
        before = holder
    return None


def changes(data, rng):
    made = [
        ("one able first", _one_able_first(data, rng)),
        ("swap", _add_swap(data, rng)),
        ("cover", _add_cover(data, rng)),
        ("vacant first", _vacant_first(data)),
        ("no effect", _no_effect(data, rng)),
        rng.choice([("day off", _add_day_off), ("report", _cut_report)]),
    ]
    made[-1] = (made[-1][0], made[-1][1](data, rng))
    return [(name, changed) for name, changed in made if changed is not None]


def compare(name, data, output, changed, changed_output):
    if name in ("one able first", "vacant first"):
        return _same(output, changed_output)
    if name == "no effect":
        return _compare_no_effect(data, output, changed, changed_output)
    return {"swap": _compare_swap, "cover": _compare_cover, "day off": _compare_day_off, "report": _compare_report}[name](
        data, output, changed, changed_output)


def _one_able_first(data, rng):
    # Kind 3. Planning: whoever takes a turn moves to the back and everybody else keeps their place, also if passed over.
    # An earlier turn that only one person can take, who then stands last as in `data`, leaves the later turns as they were.
    # With a vacant turn in between, the queue stays as it is and that person may take the next turn.
    people, last = data["people"], data["people"][-1]
    first, length = _first(data), data["turn_days"] * DAY
    midnight = data["handover"] == "00:00"
    can_gap = data["turn_days"] > 1 or midnight
    needs_gap = not any(_free(data, person, 0) for person in people[:-1])
    if needs_gap and not can_gap:
        return None
    gap = needs_gap or can_gap and rng.random() < 0.3
    changed = _earlier(data, 2 if gap else 1)
    if changed is None or not _free(changed, last, 0):
        return None
    _take_off(changed, people[:-1], changed["first_day"])
    if gap:
        _take_off(changed, people, _date(first - length + (0 if midnight else 1) * DAY))
    place = rng.randint(1, len(people) - 2) if len(people) > 2 else 0
    changed["people"] = people[:-1]
    changed["people"].insert(place, last)
    return changed if len(changed["days_off"]) <= 200 else None


def _vacant_first(data):
    # Kind 3. Planning: if nobody can take a turn, it is vacant and the queue stays as it is.
    # An earlier turn that everybody has off leaves the later turns as they were.
    changed = _earlier(data, 1)
    if changed is None:
        return None
    _take_off(changed, data["people"], changed["first_day"])
    return changed if len(changed["days_off"]) <= 200 else None


def _earlier(data, turns):
    """`data` with more turns before the first one, or None if that isn't allowed."""
    first = _first(data)
    if data["turns"] + turns > 60 or first - datetime(2000, 1, 1) < turns * data["turn_days"] * DAY:
        return None
    changed = copy.deepcopy(data)
    changed["first_day"] = _date(first - turns * data["turn_days"] * DAY)
    changed["turns"] += turns
    changed["swaps"] = [[a + turns, b + turns] for a, b in data["swaps"]]
    return changed


def _same(output, changed_output):
    if output["stretches"] != changed_output["stretches"]:
        return "the stretches changed"
    if _table(output) != _table(changed_output):
        return "the points changed"
    return None


def _no_effect(data, rng):
    changed = copy.deepcopy(data)
    people = data["people"]
    # Kind 3. Covers, Stretches: a cover cut in two for the same person is the same cover.
    long = [i for i, cover in enumerate(changed["covers"]) if _time(cover["end"]) - _time(cover["start"]) > MINUTE]
    if long and len(changed["covers"]) < 20:
        i = rng.choice(long)
        cover = changed["covers"][i]
        middle = _text(_between(rng, _time(cover["start"]) + MINUTE, _time(cover["end"])))
        changed["covers"][i:i + 1] = [{**cover, "end": middle}, {**cover, "start": middle}]
    # Kind 3. Covers: where covers overlap the later one holds, so one that lies wholly under the next has no effect.
    if data["covers"] and len(changed["covers"]) < 20:
        i = rng.randrange(len(changed["covers"]))
        cover = changed["covers"][i]
        start, end = _time(cover["start"]), _time(cover["end"])
        if rng.random() < 0.5:
            start = _between(rng, start, end)
        other = rng.choice([person for person in people if person != cover["person"]])
        changed["covers"].insert(i, {"person": other, "start": _text(start), "end": _text(end)})
    # Kind 3. Planning: a day off matters only to turns that it falls on. These dates lie outside the rota.
    first = _first(data)
    end = first + data["turns"] * data["turn_days"] * DAY
    after = end if data["handover"] == "00:00" else end + DAY
    for day in (after, first - DAY):
        if 2000 <= day.year <= 2099 and len(changed["days_off"]) + len(people) <= 200:
            _take_off(changed, people, _date(day))
    # Kind 3. Planning: turns are planned in order, so one more at the end leaves those before it as they were.
    if data["turns"] < 60 and rng.random() < 0.5:
        changed["turns"] += 1
    # Kind 3. Input, Swaps: `days_off` is in no particular order, and a swap treats its two turns alike.
    rng.shuffle(changed["days_off"])
    changed["swaps"] = [swap[::-1] for swap in changed["swaps"]]
    # Kind 3. Planning, Output: only the order of `people` counts, so other names give the same answer with those names.
    names = dict(zip(people, rng.sample(people, len(people))))
    changed["people"] = [names[person] for person in people]
    for entry in changed["days_off"] + changed["covers"]:
        entry["person"] = names[entry["person"]]
    # Kind 3. Points: only the calendar date's day of the week counts, so whole weeks later everything is the same.
    shift = rng.randint(1, 120) * 7 * DAY
    periods = [*changed["covers"], changed["report"]]
    limit = datetime(2099, 12, 31)
    latest = [_time(period["end"]) for period in periods] + [_time(entry["date"]) for entry in changed["days_off"]]
    if max(latest) + shift < limit:
        changed["first_day"] = _date(first + shift)
        for entry in changed["days_off"]:
            entry["date"] = _date(_time(entry["date"]) + shift)
        for period in periods:
            period["start"], period["end"] = (_text(_time(period[key]) + shift) for key in ("start", "end"))
    return changed


def _compare_no_effect(data, output, changed, changed_output):
    names = dict(zip(data["people"], changed["people"])) | {None: None}
    shift = _first(changed) - _first(data)
    moved = [(start + shift, end + shift, names[person]) for start, end, person in _segments(output)]
    if moved != _segments(changed_output):
        return "the stretches changed"
    if {names[person]: points for person, points in _table(output).items()} != _table(changed_output):
        return "the points changed"
    return None


def _add_swap(data, rng):
    # Kind 3. Swaps: a last swap exchanges the holders of its two turns, or changes nothing if one would not be free.
    turns, size = data["turns"], len(data["people"])
    if turns < 2 or len(data["swaps"]) >= 20:
        return None
    used = [turn for swap in data["swaps"] for turn in swap]
    one = rng.choice(used) if used and rng.random() < 0.3 else rng.randint(1, turns)
    near = [one + step for step in (1 - size, size - 1, size + 1, -size - 1) if 1 <= one + step <= turns and step]
    others = [turn for turn in range(1, turns + 1) if turn != one]
    other = rng.choice(near if near and rng.random() < 0.6 else others)
    changed = copy.deepcopy(data)
    changed["swaps"].append([one, other])
    return changed


def _compare_swap(data, output, changed, changed_output):
    a, b = (turn - 1 for turn in changed["swaps"][-1])
    seen = _holders(data, output)
    known = len(seen.get(a, ())) == 1 and len(seen.get(b, ())) == 1
    then = {}
    if known:
        (at_a,), (at_b,) = seen[a], seen[b]
        fits = (at_a is None or _free(data, at_a, b)) and (at_b is None or _free(data, at_b, a))
        then = {a: at_b, b: at_a} if fits else {a: at_a, b: at_b}
    first, length = _first(data), data["turn_days"] * DAY
    covers = _periods(data["covers"])
    for start, _, was, now in _both(data, output, changed_output):
        turn = (start - first) // length
        if turn in (a, b) and not any(s <= start < e for s, e, _ in covers):
            if known and now != then[turn]:
                return f"the last swap was not carried out as stated in turn {turn + 1}"
        elif now != was:
            return "a swap changed who is on call outside its two turns"
    return _equal_stretches_equal_points(output, changed_output)


def _add_cover(data, rng):
    # Kind 3. Covers: during a last cover its person is on call, and at all other times everything stays as it was.
    if len(data["covers"]) >= 20:
        return None
    start, end = _periods([data["report"]])[0][:2]
    inside = [(s, e) for s, e, _ in _periods(data["covers"]) if s < end and e > start]
    kind = rng.random()
    if inside and kind < 0.5:
        s, e = rng.choice(inside)
        a = _between(rng, max(s, start), min(e, end))
        b = a + rng.randint(1, 400) * MINUTE
    elif kind < 0.8:
        midnights = [day for day in _days(start, end) if day > start and day.weekday() in (0, 5)] or [start]
        middle = rng.choice(midnights)
        a, b = middle - rng.randint(0, 200) * MINUTE, middle + rng.randint(1, 200) * MINUTE
    else:
        a = _between(rng, start, end)
        b = a + rng.randint(1, 900) * MINUTE
    changed = copy.deepcopy(data)
    changed["covers"].append(
        {"person": rng.choice(data["people"]), "start": _text(max(a, start)), "end": _text(min(b, end))})
    return changed


def _compare_cover(data, output, changed, changed_output):
    a, b, person = _periods(changed["covers"])[-1]
    for start, _, was, now in _both(changed, output, changed_output):
        if a <= start < b:
            if now != person:
                return "somebody else is on call during the last cover"
        elif now != was:
            return "a cover changed who is on call outside its time"
    old, new = _table(output), _table(changed_output)
    touched = [(s, e, who) for s, e, who in _segments(output) if s <= b and e >= a]
    if all(who != person for _, _, who in touched):
        # Kind 3. Points: a new stretch of its own adds its hours, those on a Saturday or Sunday twice, rounded up.
        minutes = sum((min(b, day + DAY) - max(a, day)) // MINUTE * (2 if day.weekday() > 4 else 1) for day in _days(a, b))
        added = -(-minutes // 60)
        if new[person] != old[person] + added:
            return "the points of the last cover's person did not grow by those of the cover"
        # Kind 3, a bound. Points: whoever is replaced in a single stretch loses no more than the cover earns.
        replaced = [who for s, e, who in touched if s < b and e > a]
        if len(replaced) == 1 and replaced[0] is not None and new[replaced[0]] < old[replaced[0]] - added:
            return "the person replaced lost more points than the cover earns"
    return _equal_stretches_equal_points(output, changed_output)


def _add_day_off(data, rng):
    # Kind 3. Planning: a turn goes to the nearest person who can take it, so a day off of somebody else changes nothing.
    if len(data["days_off"]) >= 200:
        return None
    person, turn = rng.choice(data["people"]), rng.randrange(data["turns"])
    start = _first(data) + turn * data["turn_days"] * DAY
    date = _date(rng.choice([start, _between(rng, start, start + data["turn_days"] * DAY)]))
    if {"person": person, "date": date} in data["days_off"]:
        return None
    if {turn - 1 for swap in data["swaps"] for turn in swap} & set(_touched(data, date)):
        return None
    changed = copy.deepcopy(data)
    changed["days_off"].append({"person": person, "date": date})
    return changed


def _compare_day_off(data, output, changed, changed_output):
    added = changed["days_off"][-1]
    seen = _holders(data, output)
    for turn in _touched(data, added["date"]):
        if turn not in seen or added["person"] in seen[turn]:
            return None
    return _same(output, changed_output)


def _cut_report(data, rng):
    # Kind 3. Stretches: whatever lies outside `report` is cut off, and the rest stays as it was.
    start, end = _periods([data["report"]])[0][:2]
    if end - start < 3 * MINUTE:
        return None
    a = _between(rng, start, end)
    b = _between(rng, a, end) + MINUTE
    if rng.random() < 0.5:
        b = min(b, a + rng.randint(1, 3000) * MINUTE)
    changed = copy.deepcopy(data)
    changed["report"] = {"start": _text(a), "end": _text(b)}
    return changed


def _compare_report(data, output, changed, changed_output):
    if any(was != now for _, _, was, now in _both(changed, output, changed_output)):
        return "a shorter report changed who is on call"
    # Kind 3, a bound. Points: time that is cut off can't add points.
    old, new = _table(output), _table(changed_output)
    if any(new[person] > old[person] for person in old):
        return "a shorter report gave somebody more points"
    return _equal_stretches_equal_points(output, changed_output)


def _equal_stretches_equal_points(output, changed_output):
    # Kind 3. Points: they are a sum over a person's stretches, so whoever keeps the same stretches keeps the same points.
    old, new = _table(output), _table(changed_output)
    for person in old:
        before, after = ([part for part in _segments(out) if part[2] == person] for out in (output, changed_output))
        if before == after and old[person] != new[person]:
            return "somebody's points changed though their stretches did not"
    return None


def _both(data, output, changed_output):
    """(start, end, person in output, person in changed_output) for each piece of data's report in which nothing changes."""
    start, end = _periods([data["report"]])[0][:2]
    old, new = _segments(output), _segments(changed_output)
    length = data["turn_days"] * DAY
    turns = [_first(data) + turn * length for turn in range(data["turns"] + 1)]
    cuts = {start, end, *turns, *(t for s, e, _ in old + new + _periods(data["covers"]) for t in (s, e))}
    cuts = sorted(cut for cut in cuts if start <= cut <= end)
    pieces, i, j = [], 0, 0
    for a, b in zip(cuts, cuts[1:]):
        while old[i][1] <= a:
            i += 1
        while new[j][1] <= a:
            j += 1
        pieces.append((a, b, old[i][2], new[j][2]))
    return pieces


def _holders(data, output):
    """{turn: the people on call in it outside all covers}, for turns of which such time is reported. Turns count from 0."""
    first, length = _first(data), data["turn_days"] * DAY
    covers, seen = _periods(data["covers"]), {}
    for start, _, person, _ in _both(data, output, output):
        if not any(s <= start < e for s, e, _ in covers):
            seen.setdefault((start - first) // length, set()).add(person)
    return seen


def _touched(data, date):
    """The turns, counted from 0, that a date falls on."""
    first, length, day = _first(data), data["turn_days"] * DAY, _time(date)
    return [n for n in range(data["turns"]) if first + n * length < day + DAY and day < first + (n + 1) * length]


def _free(data, person, turn):
    start = _first(data) + turn * data["turn_days"] * DAY
    end = start + data["turn_days"] * DAY
    return not any(off["person"] == person and start < _time(off["date"]) + DAY and _time(off["date"]) < end
                   for off in data["days_off"])


def _take_off(data, people, date):
    """Gives `people` a day off, in place, leaving out those who have it already."""
    have = {off["person"] for off in data["days_off"] if off["date"] == date}
    data["days_off"] += [{"person": person, "date": date} for person in people if person not in have]


def _segments(output):
    return [(_time(row["start"]), _time(row["end"]), row["person"]) for row in output["stretches"]]


def _periods(rows):
    return [(_time(row["start"]), _time(row["end"]), row.get("person")) for row in rows]


def _table(output):
    return {row["person"]: row["points"] for row in output["points"]}


def _days(start, end):
    """The midnights at which the dates of a period begin."""
    day, days = start.replace(hour=0, minute=0), []
    while day < end:
        days.append(day)
        day += DAY
    return days


def _between(rng, start, end):
    """A minute of the period."""
    return start + rng.randrange((end - start) // MINUTE) * MINUTE


def _first(data):
    return _time(f"{data['first_day']}T{data['handover']}")


def _time(text):
    return datetime.fromisoformat(text)


def _date(time):
    return time.date().isoformat()


def _text(time):
    return time.isoformat(timespec="minutes")
