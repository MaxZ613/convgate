"""Properties of a right answer. The number in brackets is the kind: 1 a fact about the output, 2 a conserved total,
3 the known effect of a change."""
import copy
import re
from collections import defaultdict
from datetime import date, datetime, timedelta

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)
LOW, HIGH = datetime(2000, 1, 1), datetime(2099, 12, 31, 23, 59)
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}")


# ---------------------------------------------------------------- reading

def _time(text):
    return datetime.fromisoformat(text)


def _text(time):
    return time.isoformat(timespec="minutes")


def _period(value):
    return _time(value["start"]), _time(value["end"])


def _turns(data):
    """[(start, end), ...] of the turns, numbered from 0."""
    first, length = _time(f"{data['first_day']}T{data['handover']}"), data["turn_days"] * DAY
    return [(first + n * length, first + (n + 1) * length) for n in range(data["turns"])]


def _off(data):
    off = defaultdict(set)
    for entry in data["days_off"]:
        off[entry["person"]].add(date.fromisoformat(entry["date"]))
    return off


def _is_free(dates, turn):
    """Whether none of the dates overlaps the period `turn`."""
    return not any(turn[0].date() <= day <= (turn[1] - MINUTE).date() for day in dates)


def _stretches(output):
    return [(*_period(row), row["person"]) for row in output["stretches"]]


def _points(output):
    return {row["person"]: row["points"] for row in output["points"]}


def _own(output):
    own = defaultdict(list)
    for a, b, person in _stretches(output):
        own[person].append((a, b))
    return own


# ---------------------------------------------------------------- periods

def _within(rows, start, end):
    return [(max(a, start), min(b, end), who) for a, b, who in rows if max(a, start) < min(b, end)]


def _without(rows, start, end):
    """The rows with the time from start to end taken out."""
    left = []
    for a, b, who in rows:
        if a < min(b, start):
            left.append((a, min(b, start), who))
        if max(a, end) < b:
            left.append((max(a, end), b, who))
    return left


def _uncovered(start, end, covers):
    rows = [(start, end, None)]
    for cover in covers:
        rows = _without(rows, *_period(cover))
    return [(a, b) for a, b, _ in rows]


def _joined(rows):
    joined = []
    for a, b, who in sorted(rows, key=lambda row: row[0]):
        if joined and joined[-1][1] == a and joined[-1][2] == who:
            joined[-1] = (joined[-1][0], b, who)
        else:
            joined.append((a, b, who))
    return joined


def _replaced(rows, periods, person):
    for a, b in periods:
        rows = [*_without(rows, a, b), (a, b, person)]
    return rows


def _holders(data, output):
    """For each turn the set of people seen in its reported time outside all covers."""
    rows, (start, end) = _stretches(output), _period(data["report"])
    seen = []
    for a, b in _turns(data):
        a, b = max(a, start), min(b, end)
        parts = _uncovered(a, b, data["covers"]) if a < b else []
        seen.append({who for part in parts for _, _, who in _within(rows, *part)})
    return seen


# ---------------------------------------------------------------- check

def check(data, output):
    # (1) Output: exactly the keys shown, lists of objects, integers, times as YYYY-MM-DDTHH:MM, names from `people`.
    if type(output) is not dict or set(output) != {"stretches", "points"}:
        return "not an object with the keys stretches and points"
    if type(output["stretches"]) is not list or type(output["points"]) is not list:
        return "stretches and points must be lists"
    people = data["people"]
    for row in output["stretches"]:
        if type(row) is not dict or set(row) != {"start", "end", "person"}:
            return "a stretch without exactly the keys start, end and person"
        if not all(type(row[key]) is str and TIME.fullmatch(row[key]) for key in ("start", "end")):
            return "a time that is not YYYY-MM-DDTHH:MM"
        if row["person"] is not None and (type(row["person"]) is not str or row["person"] not in people):
            return "a stretch of somebody who is not in people"
    for row in output["points"]:
        if type(row) is not dict or set(row) != {"person", "points"}:
            return "an entry of points without exactly the keys person and points"
        if type(row["person"]) is not str or type(row["points"]) is not int or row["points"] < 0:
            return "points must be a whole number for a name"

    # (1) Output: `points` has one entry for everyone in `people`.
    if sorted(row["person"] for row in output["points"]) != sorted(people):
        return "points does not have everyone once"
    # (1) Output: the most points first, equal points in the order of `people`.
    for one, other in zip(output["points"], output["points"][1:]):
        if (-one["points"], people.index(one["person"])) > (-other["points"], people.index(other["person"])):
            return "points is in the wrong order"

    # (1) Stretches: they lie in the reported time, are not empty, and follow each other without a gap, earliest first.
    rows, (start, end) = _stretches(output), _period(data["report"])
    if any(not start <= a < b <= end for a, b, _ in rows):
        return "a stretch is empty or outside the reported time"
    if any(one[1] != other[0] for one, other in zip(rows, rows[1:])):
        return "a stretch does not start where the one before it ends"
    # (2) Output: `stretches` covers the whole reported time, so the lengths add up to it.
    if sum((b - a for a, b, _ in rows), timedelta()) != end - start:
        return "the stretches do not add up to the reported time"
    # (1) Stretches: a stretch runs on while the person stays the same, so neighbours differ.
    if any(one[2] == other[2] for one, other in zip(rows, rows[1:])):
        return "two neighbouring stretches of the same person"

    # (1) Points, bounds: an hour gives at least one point, and each stretch is rounded up by itself.
    points, own = _points(output), _own(output)
    for person in people:
        if points[person] < sum(-((a - b) // timedelta(hours=1)) for a, b in own[person]):
            return f"{person} has fewer points than hours"
    # (1) Points, bounds: an hour gives at most two points, and each stretch is rounded up by itself.
    for person in own:
        if person is not None and points[person] > sum(-((a - b) // timedelta(minutes=30)) for a, b in own[person]):
            return f"{person} has more points than twice the hours"
    # (1) Points: they are earned in stretches only.
    if any(points[person] and not own[person] for person in people):
        return "points for somebody without a stretch"

    # (1) Turns, covers: outside the covers a turn has one person, or nobody, from its start to its end.
    seen = _holders(data, output)
    if any(len(who) > 1 for who in seen):
        return "a turn changes hands without a cover"
    # (1) Planning, swaps: nobody has a turn for which they are not free.
    off = _off(data)
    for turn, who in zip(_turns(data), seen):
        if any(person is not None and not _is_free(off[person], turn) for person in who):
            return "somebody has a turn that touches their day off"
    # (1) Planning: two turns in a row are never planned for one person. Only turns that no swap names.
    named = {turn - 1 for swap in data["swaps"] for turn in swap}
    for n in range(1, len(seen)):
        if n not in named and n - 1 not in named and (seen[n] & seen[n - 1]) - {None}:
            return "two turns in a row for one person without a swap"
    return None


# ---------------------------------------------------------------- changes

def changes(data, rng):
    made = []
    for name, change in rng.sample(sorted(CHANGES.items()), len(CHANGES)):
        changed = change(copy.deepcopy(data), rng)
        if changed is not None and changed != data:
            made.append((name, changed))
        if len(made) == 3:
            break
    return made


def _cover(person, start, end):
    return {"person": person, "start": _text(start), "end": _text(end)}


def _add_cover(data, rng):
    """One more cover, anywhere in the list."""
    if len(data["covers"]) >= 20:
        return None
    start, end = _period(data["report"])
    marks = [time for turn in _turns(data) for time in turn] + [time for cover in data["covers"] for time in _period(cover)]
    marks = [time for time in marks if start <= time <= end] + [start, end]

    def pick():
        if rng.random() < 0.6:
            return rng.choice(marks)
        return start + rng.randint(0, (end - start) // MINUTE) * MINUTE

    a = pick()
    b = pick() if rng.random() < 0.3 else a + rng.choice([-1, 1]) * rng.choice([1, 25, 60, 200, 1000, 1440]) * MINUTE
    a, b = max(min(a, b), LOW), min(max(a, b), HIGH)
    if a >= b:
        return None
    place = rng.choice([0, len(data["covers"]), rng.randint(0, len(data["covers"]))])
    data["covers"].insert(place, _cover(rng.choice(data["people"]), a, b))
    return data


def _add_swap(data, rng):
    """One more swap, after the others."""
    if len(data["swaps"]) >= 20 or data["turns"] < 2:
        return None
    start, end = _period(data["report"])
    inside = [n for n, (a, b) in enumerate(_turns(data), 1)
              if max(a, start) < min(b, end) and _uncovered(max(a, start), min(b, end), data["covers"])]
    turns = inside if len(inside) > 1 else range(1, data["turns"] + 1)
    named = [n for n in turns if any(n in swap for swap in data["swaps"])]
    periods, off = _turns(data), _off(data)
    aim = rng.random() < 0.6
    for _ in range(8):
        pair = rng.sample(turns, 2)
        if named and rng.random() < 0.5:
            one = rng.choice(named)
            pair = [one, rng.choice([n for n in turns if n != one])]
        both = [person for person in data["people"] if all(_is_free(off[person], periods[n - 1]) for n in pair)]
        if len(both) > 1 or not aim:
            break
    data["swaps"].append(pair)
    return data


def _shorten(data, rng):
    """The report loses some time at its start, its end or both, each time from a single date."""
    sides = rng.choice([("start",), ("end",), ("end",), ("start", "end"), ("start", "end")])
    for side in sides:
        start, end = _period(data["report"])
        if side == "start":
            day, room = start, min(start.replace(hour=0, minute=0) + DAY, end - MINUTE) - start
        else:
            day = end - MINUTE
            room = end - max(day.replace(hour=0, minute=0), start + MINUTE)
        room //= MINUTE
        if room < 1:
            continue
        unit = 30 if day.weekday() >= 5 else 60
        most = room // unit
        cut = (rng.choice([1, most, rng.randint(1, most)]) * unit if most else rng.randint(1, room)) * MINUTE
        data["report"] = {"start": _text(start + cut), "end": _text(end)} if side == "start" else \
            {"start": _text(start), "end": _text(end - cut)}
    return data


def _move(data, rng):
    """Everything is moved by the same time, and the people get other names."""
    turns, handover = _turns(data), _time(f"{data['first_day']}T{data['handover']}")
    minute = handover.hour * 60 + handover.minute
    minutes = 0
    if rng.random() < 0.6 and (minute or not data["days_off"]):
        low = 1 if data["days_off"] else 0
        goals = [rng.randint(low, 1439), *[60 * hour for hour in rng.sample(range(1, 24), 2)]]
        minutes = rng.choice(goals) - minute
    times = [turns[0][0], turns[-1][1] - MINUTE, *_period(data["report"])]
    times += [time for cover in data["covers"] for time in _period(cover)]
    times += [_time(entry["date"]) for entry in data["days_off"]]
    low, high = (LOW - min(times)) // DAY + 2, (HIGH - max(times)) // DAY - 2
    wanted = rng.choice([0, 7, -7, 364, -371, 1463]) + rng.choice([0, 0, 0, 1, 2, 3, 4, 5, 6])
    days = next((n for n in (wanted, -wanted) if low <= n <= high), None)
    if days is None:
        return None

    names = _new_names(rng, len(data["people"]))
    name = dict(zip(data["people"], names))
    shift = timedelta(days=days, minutes=minutes)
    first = turns[0][0] + shift
    data["people"] = names
    data["first_day"], data["handover"] = first.date().isoformat(), first.strftime("%H:%M")
    for entry in data["days_off"]:
        entry["person"] = name[entry["person"]]
        entry["date"] = (date.fromisoformat(entry["date"]) + days * DAY).isoformat()
    for period in [*data["covers"], data["report"]]:
        a, b = _period(period)
        period["start"], period["end"] = _text(a + shift), _text(b + shift)
        if "person" in period:
            period["person"] = name[period["person"]]
    return data


def _new_names(rng, n, taken=()):
    names = []
    while len(names) < n:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 5)))
        if name not in names and name not in taken:
            names.append(name)
    return names


def _reword(data, rng):
    """Several changes at once, none of which may have an effect."""
    if rng.random() < 0.9:
        _earlier_turns(data, rng)
    if rng.random() < 0.3:
        more = rng.randint(1, 3)
        if data["turns"] + more <= 60 and _turns(data)[-1][1] + more * data["turn_days"] * DAY <= HIGH:
            data["turns"] += more
    if rng.random() < 0.3:
        _never_free(data, rng)
    _idle_days_off(data, rng)
    _idle_covers(data, rng)
    if data["turns"] > 1 and len(data["swaps"]) <= 18 and rng.random() < 0.4:
        # The same swap twice in a row undoes itself: everybody is free for a turn they had.
        pair, place = rng.sample(range(1, data["turns"] + 1), 2), rng.randint(0, len(data["swaps"]))
        data["swaps"][place:place] = [pair, pair[::-1]]
    data["swaps"] = [pair[::rng.choice([1, -1])] for pair in data["swaps"]]
    rng.shuffle(data["days_off"])
    return data


def _earlier_turns(data, rng):
    """Turns before the first one, after which the queue is again the old `people`."""
    turns = _turns(data)
    others_free = any(_is_free(_off(data)[person], turns[0]) for person in data["people"][:-1])
    for _ in range(6):
        number = rng.choice([1, 1, 2, 2, 3, 4])
        if data["turns"] + number > 60 or turns[0][0] - number * data["turn_days"] * DAY < LOW:
            continue
        made = _try_earlier(data, rng, number, others_free)
        if made and len(data["days_off"]) + len(made[1]) <= 200:
            people, extra = made
            data["people"] = people
            data["days_off"] += [{"person": person, "date": day.isoformat()} for person, day in extra]
            data["first_day"] = (turns[0][0] - number * data["turn_days"] * DAY).date().isoformat()
            data["turns"] += number
            data["swaps"] = [[a + number, b + number] for a, b in data["swaps"]]
            return


def _try_earlier(data, rng, number, others_free):
    first, length, off = _turns(data)[0][0], data["turn_days"] * DAY, _off(data)
    queue, extra, next_is_vacant = data["people"][:], [], False
    for back in range(1, number + 1):
        turn = (first - back * length, first - (back - 1) * length)
        # dates that overlap this turn and no other
        alone = [turn[0].date() + n * DAY for n in range(data["turn_days"] + 1)]
        alone = [day for day in alone if datetime(day.year, day.month, day.day) + DAY <= turn[1]
                 and (back == number or datetime(day.year, day.month, day.day) >= turn[0])]
        last = queue[-1]
        may_have = _is_free(off[last], turn) and (back > 1 or others_free or next_is_vacant)
        if back == 1 and not others_free and number > 1:
            may_have = False
        if may_have and rng.random() < 0.7:
            place = rng.randint(0, len(queue) - 2)
            away, queue = queue[:place], [*queue[:place], last, *queue[place:-1]]
            next_is_vacant = False
        else:
            away, next_is_vacant = queue, True
        for person in away:
            if _is_free(off[person], turn):
                if not alone:
                    return None
                extra.append((person, rng.choice(alone)))
    return queue, extra


def _never_free(data, rng):
    """One more person, with a day off in every turn."""
    if len(data["people"]) >= 12 or len(data["days_off"]) + data["turns"] > 200 or _turns(data)[-1][1] > HIGH:
        return
    person = _new_names(rng, 1, data["people"])[0]
    data["people"].insert(rng.randint(0, len(data["people"])), person)
    dates = {(a + rng.randint(0, data["turn_days"] - 1) * DAY).date() for a, _ in _turns(data)}
    data["days_off"] += [{"person": person, "date": day.isoformat()} for day in sorted(dates)]


def _idle_days_off(data, rng):
    """Days off that make nobody less free: each turn they touch, if any, is one the person was not free for already."""
    turns, off = _turns(data), _off(data)
    length, options = data["turns"] * data["turn_days"], []
    for person in data["people"]:
        busy = [turn for turn in turns if not _is_free(off[person], turn)]
        days = {turn[0].date() + n * DAY for turn in busy for n in range(data["turn_days"] + 1)}
        days |= {turns[0][0].date() + n * DAY for n in (-1, length, length + 1)}
        for day in sorted(days - off[person]):
            if LOW.date() <= day <= HIGH.date():
                touched = [turn for turn in turns if not _is_free({day}, turn)]
                if all(turn in busy for turn in touched):
                    options.append({"person": person, "date": day.isoformat()})
    room = min(len(options), 200 - len(data["days_off"]), 12)
    data["days_off"] += rng.sample(options, room)


def _idle_covers(data, rng):
    """A cover in two parts, a cover hidden by a later one, and covers that end or start where the report starts or ends."""
    covers = []
    room = 20 - len(data["covers"])
    for cover in data["covers"]:
        a, b = _period(cover)
        length = (b - a) // MINUTE
        if room and rng.random() < 0.3:
            x, y = sorted((rng.randint(0, length), rng.randint(0, length)))
            x, y = rng.choice([(x, y), (0, length)])
            if x < y:
                covers.append(_cover(rng.choice(data["people"]), a + x * MINUTE, a + y * MINUTE))
                room -= 1
        if room and length > 1 and rng.random() < 0.6:
            middle = a + rng.randint(1, length - 1) * MINUTE
            parts = [_cover(cover["person"], a, middle), _cover(cover["person"], middle, b)]
            covers += parts[::rng.choice([1, -1])]
            room -= 1
        else:
            covers.append(cover)
    start, end = _period(data["report"])
    for side in rng.sample(["before", "after"], 2):
        length = rng.choice([1, 45, 700, 3000]) * MINUTE
        a, b = (start - length, start) if side == "before" else (end, end + length)
        if room and LOW <= a and b <= HIGH and rng.random() < 0.5:
            covers.insert(rng.randint(0, len(covers)), _cover(rng.choice(data["people"]), a, b))
            room -= 1
    data["covers"] = covers


CHANGES = {"cover": _add_cover, "swap": _add_swap, "shorter": _shorten, "moved": _move, "reworded": _reword}


# ---------------------------------------------------------------- compare

def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _same_stretches_same_points(output, changed_output):
    # (3) Points: they come from a person's own stretches, so whoever keeps all stretches in a change keeps the points.
    before, after = _own(output), _own(changed_output)
    old, new = _points(output), _points(changed_output)
    for person in old:
        if before[person] == after[person] and old[person] != new[person]:
            return f"the stretches of {person} stay the same and the points do not"
    return None


def _after_cover(data, output, changed, changed_output):
    # (3) Covers: during the added cover its person is on call, except where a later cover holds. All other time stays.
    old, new = data["covers"], changed["covers"]
    place = next((n for n, cover in enumerate(old) if cover != new[n]), len(old))
    (a, b), (start, end) = _period(new[place]), _period(data["report"])
    a, b = max(a, start), min(b, end)
    parts = _uncovered(a, b, new[place + 1:]) if a < b else []
    if _joined(_replaced(_stretches(output), parts, new[place]["person"])) != _stretches(changed_output):
        return "one more cover did not have just its own effect"
    return _same_stretches_same_points(output, changed_output)


def _after_swap(data, output, changed, changed_output):
    # (3) Swaps: the added last swap exchanges the people of its two turns, or changes nothing if one of them is not free
    # for the other turn. All other turns and all covers stay.
    turns, off, seen = _turns(data), _off(data), _holders(data, output)
    x, y = (turn - 1 for turn in changed["swaps"][-1])
    start, end = _period(data["report"])
    parts = {}
    for n in (x, y):
        a, b = max(turns[n][0], start), min(turns[n][1], end)
        parts[n] = _uncovered(a, b, data["covers"]) if a < b else []
    before, after = _stretches(output), _stretches(changed_output)
    if parts[x] and parts[y]:
        (one,), (other,) = seen[x], seen[y]
        if (one is None or _is_free(off[one], turns[y])) and (other is None or _is_free(off[other], turns[x])):
            before = _replaced(_replaced(before, parts[x], other), parts[y], one)
    else:
        for part in [*parts[x], *parts[y]]:
            before, after = _without(before, *part), _without(after, *part)
    if _joined(before) != _joined(after):
        return "one more swap did not have just its own effect"
    return _same_stretches_same_points(output, changed_output)


def _after_shorter(data, output, changed, changed_output):
    # (3) Stretches: what lies outside a shorter report is cut off, and the rest stays.
    (start, end), (new_start, new_end) = _period(data["report"]), _period(changed["report"])
    rows = _stretches(output)
    if _within(rows, new_start, new_end) != _stretches(changed_output):
        return "a shorter report did not just cut off the rest"
    # (3) Points: time cut off a stretch costs one point an hour, on a Saturday or Sunday two. Each cut lies within one date.
    # Where that is not a whole number of points, only: nobody gets more.
    old, new = _points(output), _points(changed_output)
    lost, uneven = defaultdict(int), set()
    for a, b in ((start, new_start), (new_end, end)):
        for c, d, person in _within(rows, a, b):
            minutes = (d - c) // MINUTE * (2 if a.weekday() >= 5 else 1)
            lost[person] += minutes // 60
            if minutes % 60:
                uneven.add(person)
    for person in old:
        fall = old[person] - new[person]
        if fall < 0 or person not in uneven and fall != lost[person]:
            return f"the points of {person} do not fit the time that was cut off"
    return None


def _kind_of_days(start, end):
    """True if the period has only Saturdays and Sundays, False if it has none, None if it has both."""
    days = {(start.date() + n * DAY).weekday() >= 5 for n in range(((end - MINUTE).date() - start.date()).days + 1)}
    return days.pop() if len(days) == 1 else None


def _after_move(data, output, changed, changed_output):
    # (3) All times moved alike and new names, every turn touching the same days off: the stretches move along.
    name = dict(zip(data["people"], changed["people"])) | {None: None}
    shift = _turns(changed)[0][0] - _turns(data)[0][0]
    if [(a + shift, b + shift, name[who]) for a, b, who in _stretches(output)] != _stretches(changed_output):
        return "moving all times did not just move the stretches"
    # (3) Points: hours on Saturday and Sunday count twice. A person's points stay if all their stretches keep their time on such
    # days, and double (or halve), up to the rounding of each stretch, if all go from none to only such days (or back).
    days = (date.fromisoformat(changed["first_day"]) - date.fromisoformat(data["first_day"])).days
    old, new, own = _points(output), _points(changed_output), _own(output)
    for person in data["people"]:
        effects = {_effect(a, b, shift, days) for a, b in own[person]}
        before, after, number = old[person], new[name[person]], len(own[person])
        if effects <= {"stays"} and before != after:
            return f"the points of {person} change although the days count the same"
        if effects == {"doubles"} and not 2 * before - number <= after <= 2 * before:
            return f"the points of {person} do not double"
        if effects == {"halves"} and not 2 * after - number <= before <= 2 * after:
            return f"the points of {person} do not halve"
    return None


def _effect(start, end, shift, days):
    a, b = start + shift, end + shift
    if days % 7 == 0 and a.date() - start.date() == b.date() - end.date() == days * DAY \
            and (start.weekday() >= 5) == (end.weekday() >= 5):
        return "stays"
    before, after = _kind_of_days(start, end), _kind_of_days(a, b)
    if before is None or after is None:
        return "unknown"
    return "stays" if before == after else "doubles" if after else "halves"


def _after_reword(data, output, changed, changed_output):
    # (3) No effect, by the rules named here. Planning: turns after the others; turns before the first one that leave the queue
    # as `people` was; one more person who is never free; days off that touch only turns the person was not free for, or none.
    # Swaps: the two numbers of a pair exchanged; a swap and at once the same again. Covers: one cut in two; one hidden by a
    # later one; one outside the report. Input: the order of `days_off`.
    if _stretches(output) != _stretches(changed_output):
        return "the stretches change although nothing in the rules does"
    old, new = _points(output), _points(changed_output)
    if any(old[person] != new[person] for person in old):
        return "the points change although nothing in the rules does"
    return None


COMPARE = {"cover": _after_cover, "swap": _after_swap, "shorter": _after_shorter, "moved": _after_move, "reworded": _after_reword}
