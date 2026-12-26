"""Properties of right answers for room_bookings, for a grader without a reference answer.

Kinds: 1 a fact about the output that needs no working out, 2 a conserved total, 3 the effect of a known change.
"""
import copy
from collections import Counter
from datetime import date, datetime, timedelta

KEYS = {"date", "start", "room", "series", "granted", "blocked_by"}
MOST_APART = timedelta(minutes=1440 + 120)  # the longest booking and the longest gap


def _day(text):
    return date.fromisoformat(text)


def _plus(text, days):
    return str(_day(text) + timedelta(days))


def _begin(row):
    return datetime.fromisoformat(f"{row['date']}T{row['start']}")


def _is_open(data, day):
    return data["from"] <= day <= data["to"] and day not in data["closed"]


def _fits(series, day):
    """Bounds on the dates of a series: False for days that can't be one. True does not mean that the day is one."""
    if day < series["first"] or (series["stop"] and day >= series["stop"]):
        return False
    if series["repeat"] == "weekly":
        return _day(day).isoweekday() in series["weekdays"]
    return day[8:] == series["first"][8:]


def _origins(series, day, start):
    """The days from which a booking of the series at this day and start may come."""
    found = {move["date"] for move in series["moves"] if (move["to_date"], move["to_start"]) == (day, start)}
    if start == series["start"] and all(move["date"] != day for move in series["moves"]):
        found.add(day)
    return {origin for origin in found if _fits(series, origin) and origin not in series["skip"]}


# ---------------------------------------------------------------------------------------------------------------- check


def check(data, output):
    # Kind 1, shape. "A list with one entry for each booking", "Objects have exactly the keys shown."
    if type(output) is not list:
        return "not a list"
    series = {s["id"]: s for s in data["series"]}
    place = {s["id"]: i for i, s in enumerate(data["series"])}
    gaps = {room["name"]: room["gap"] for room in data["rooms"]}
    for i, row in enumerate(output):
        if type(row) is not dict or set(row) != KEYS:
            return f"entry {i}: not an object with the right keys"
        if any(type(row[key]) is not str for key in ("date", "start", "room", "series")) or type(row["granted"]) is not bool:
            return f"entry {i}: a value has the wrong type"
        # Kind 1, names that occur in the input. "`series` is the id of its series", a room is one of the `rooms`.
        if row["series"] not in series or row["room"] not in gaps:
            return f"entry {i}: unknown series or room"
        # Kind 1, shape. "`blocked_by` is `null` for a granted booking. For a refused one, it is the id of the series".
        if row["granted"] != (row["blocked_by"] is None):
            return f"entry {i}: blocked_by does not go with granted"
        if row["blocked_by"] is not None and (type(row["blocked_by"]) is not str or row["blocked_by"] not in series):
            return f"entry {i}: blocked_by is no series"
        # Kind 1, bounds. "Bookings whose day is closed or outside the period are dropped."
        if not _is_open(data, row["date"]):
            return f"entry {i}: on a closed day or outside the period"
        # Kind 1, bounds. Bookings start at `start` or where a move puts them; their dates are not before `first`, are
        # before `stop`, are not skipped, and are on one of `weekdays` or on the day of the month of `first`.
        if not _origins(series[row["series"]], row["date"], row["start"]):
            return f"entry {i}: the series can't have a booking then"

    # Kind 1, no repeats. "A series has one booking for each of its dates".
    for (name, day, start), n in Counter((r["series"], r["date"], r["start"]) for r in output).items():
        if n > len(_origins(series[name], day, start)):
            return f"{name} has a booking on {day} at {start} too often"
    # Kind 1, bound. "`times` is the largest number of dates the series has".
    for name, n in Counter(r["series"] for r in output).items():
        if series[name]["times"] is not None and n > series[name]["times"]:
            return f"{name} has more bookings than times"
    # Kind 1. The bookings of one series are all in one room.
    if len({(r["series"], r["room"]) for r in output}) != len({r["series"] for r in output}):
        return "a series has bookings in two rooms"

    for i, (one, two) in enumerate(zip(output, output[1:])):
        # Kind 1, order. "ordered by `date` and then `start`, earliest first, then by `room` in alphabetical order."
        a, b = ((r["date"], r["start"], r["room"]) for r in (one, two))
        if a > b:
            return f"entries {i} and {i + 1} are in the wrong order"
        # Kind 1, order. Equal entries "are in the order in which they were considered": higher priority first, and
        # with equal priority and no moves by place.
        if a == b and _surely_after(series, place, one["series"], two["series"]):
            return f"entries {i} and {i + 1} are equal and in the wrong order"

    for name, gap in gaps.items():
        rows = [(_begin(r), r) for r in output if r["room"] == name]
        granted = [(begin, r) for begin, r in rows if r["granted"]]
        # Kind 1, bound. A booking is granted only "if it clashes with none of the bookings granted before it", so two
        # granted ones in a room are at least a length and a gap apart.
        for (begin, one), (later, two) in zip(granted, granted[1:]):
            if later - begin < timedelta(minutes=series[one["series"]]["minutes"] + gap):
                return f"{one['series']} and {two['series']} are both granted on {two['date']} but clash"
        # Kind 1, bound. The booking named was granted before, is in the same room and not further away than the longest
        # booking and gap; one granted before has no lower priority, and with equal priority and no moves no later place.
        for begin, row in rows:
            if not row["granted"] and not any(
                other["series"] == row["blocked_by"] and abs(begin - at) < MOST_APART for at, other in granted
            ):
                return f"{row['series']} on {row['date']} is blocked by a series with nothing granted near it"
            if not row["granted"] and _surely_after(series, place, row["blocked_by"], row["series"]):
                return f"{row['series']} on {row['date']} is blocked by a series that is considered later"
    return None


def _surely_after(series, place, one, two):
    """Whether every booking of series `one` is considered after every booking of series `two`."""
    a, b = series[one], series[two]
    if a["priority"] != b["priority"]:
        return a["priority"] < b["priority"]
    return not a["moves"] and not b["moves"] and place[one] > place[two]


# ----------------------------------------------------------------------------------- additions, each in a room of its own
#
# Kind 3, items added whose whole effect the spec states directly. Each addition is a new room with one to three new
# series. Other rooms are not affected, and the new entries are the ones named at each addition. A maker gives the new
# series, or None if the addition doesn't fit the input. An effect gives the new entries as (series, day, start, series
# of the booking it clashed with or None), in the order of the output.


def _clock(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def _at(day, minute):
    """The day and the time of day that lie `minute` minutes after the start of `day`."""
    return _plus(day, minute // 1440), _clock(minute % 1440)


def _new(day, start, minutes, priority, **more):
    return {"id": "", "room": "", "priority": priority, "first": day, "repeat": "monthly", "every": 1, "weekdays": [],
            "times": 1, "stop": None, "start": start, "minutes": minutes, "skip": [], "moves": []} | more


def _once(rng, day, start, minutes, priority):
    """A series whose only date is `day`: `first` is one if its weekday or day fits, and `times` or `stop` ends it."""
    every, week = rng.randint(1, 12), [_day(day).isoweekday()]
    return _new(day, start, minutes, priority, **rng.choice([
        {"every": every},
        {"every": every, "repeat": "weekly", "weekdays": week},
        {"every": every, "repeat": "weekly", "weekdays": week, "times": None, "stop": _plus(day, rng.randint(1, 7))},
    ]))


def _moved(rng, origin, day, start, minutes, priority):
    """A series whose only booking is moved from `origin` to `day` at `start`."""
    series = _once(rng, origin, rng.choice([start, _clock(rng.randint(0, 1439))]), minutes, priority)
    return series | {"moves": [{"date": origin, "to_date": day, "to_start": start}]}


def _row(series, blocker=None):
    """The entry of the only booking of a series."""
    if series["moves"]:
        return series["id"], series["moves"][0]["to_date"], series["moves"][0]["to_start"], blocker
    return series["id"], series["first"], series["start"], blocker


def _open_days(data):
    days = ((_day(data["to"]) - _day(data["from"])).days + 1)
    return [day for day in (_plus(data["from"], i) for i in range(days)) if _is_open(data, day)]


def _pair(data, rng, day, gap, between):
    """Two single bookings with `between` minutes from the end of the earlier to the start of the later one."""
    lengths = [rng.choice([1, 30, 60, 240, 1440]), rng.choice([1, 30, 60, 240])]
    begin = rng.choice([rng.randint(0, 1439), 540, 1380])
    other = begin + lengths[0] + between if rng.random() < 0.5 else begin - between - lengths[1]
    days = [_at(day, begin), _at(day, other)]
    if not all(_is_open(data, d) for d, _ in days):
        return None
    high = rng.randint(2, 9)
    return [_once(rng, *days[0], lengths[0], high), _once(rng, *days[1], lengths[1], rng.choice([high, high - 1]))]


# Kind 3. "Two bookings clash if they overlap or if there are fewer than `gap` minutes between": with exactly `gap`, both are granted.
def _make_gap_kept(data, rng, day, gap):
    return _pair(data, rng, day, gap, gap)


def _effect_gap_kept(new):
    return [_row(new[0]), _row(new[1])]


# Kind 3. The same rule: with one minute less than `gap`, the one considered later is refused.
def _make_gap_short(data, rng, day, gap):
    return _pair(data, rng, day, gap, gap - 1)


def _effect_gap_short(new):
    return [_row(new[0]), _row(new[1], new[0]["id"])]


# Kind 3. "then by the place of their series in `series`": of two alike, both moved or both not, the first in the list is granted.
def _make_place(data, rng, day, gap):
    start, priority = _clock(rng.randint(0, 1439)), rng.randint(1, 9)
    if rng.random() < 0.5:
        return [_moved(rng, _plus(day, rng.randint(-9, 9)), day, start, 60, priority) for _ in range(2)]
    return [_once(rng, day, start, rng.randint(1, 300), priority) for _ in range(2)]


def _effect_place(new):
    return [_row(new[0]), _row(new[1], new[0]["id"])]


# Kind 3. "bookings with a higher `priority` number first", also if moved and later in the list.
def _make_priority(data, rng, day, gap):
    start, low = _clock(rng.randint(0, 1439)), rng.randint(1, 8)
    high = rng.choice([_once(rng, day, start, 60, low + 1),
                       _moved(rng, _plus(day, rng.randint(-9, 9)), day, start, 60, low + 1)])
    return [_once(rng, day, start, 60, low), high]


def _effect_priority(new):
    return [_row(new[1]), _row(new[0], new[1]["id"])]


# Kind 3. "with equal priority, bookings that were not moved before bookings that were moved", also if moved to where it was.
def _make_moved_later(data, rng, day, gap):
    start, priority = _clock(rng.randint(0, 1439)), rng.randint(1, 9)
    moved = _moved(rng, rng.choice([day, _plus(day, rng.randint(-9, 9))]), day, start, 60, priority)
    if moved["first"] == day:
        moved["start"] = start
    return [moved, _once(rng, day, start, 60, priority)]


def _effect_moved_later(new):
    return [_row(new[1]), _row(new[0], new[1]["id"])]


# Kind 3. "within one series, by series date, earliest first. For a moved booking this is the `date` it was moved from."
def _make_series_date(data, rng, day, gap):
    first, begin, later = _plus(day, rng.choice([-7, 0, rng.randint(-15, 8)])), rng.randint(0, 1380), rng.randint(1, 59)
    moves = [{"date": _plus(first, 7), "to_date": day, "to_start": _clock(begin)},
             {"date": first, "to_date": day, "to_start": _clock(begin + later)}]
    return [_new(first, _clock(begin), 60, rng.randint(1, 9), repeat="weekly", weekdays=[_day(first).isoweekday()],
                 times=2, moves=moves)]


def _effect_series_date(new):
    (second, first), name = new[0]["moves"], new[0]["id"]
    return [(name, second["to_date"], second["to_start"], name), (name, first["to_date"], first["to_start"], None)]


# Kind 3. "If it clashed with several bookings that were granted before it, the one that starts earliest is named."
def _make_earliest(data, rng, day, gap):
    begin = rng.randint(30, 900)
    second = begin + 30 + gap + rng.randint(0, 60)
    third = begin + rng.choice([-20, 10])
    return [_once(rng, day, _clock(second), 30, 8), _once(rng, day, _clock(begin), 30, rng.choice([5, 8])),
            _once(rng, day, _clock(third), second + 10 - third, rng.randint(1, 4))]


def _effect_earliest(new):
    return [_row(new[0]), _row(new[1]), _row(new[2], new[1]["id"])]


# Kind 3. "granted if it clashes with none of the bookings granted before it": a refused booking is no obstacle.
def _make_refused(data, rng, day, gap):
    begin = rng.randint(0, 900)
    return [_once(rng, day, _clock(begin), 60, 9), _once(rng, day, _clock(begin + 30), 120, rng.randint(6, 9)),
            _once(rng, day, _clock(begin + 60 + gap), 30, rng.randint(1, 5))]


def _effect_refused(new):
    return [_row(new[0]), _row(new[1], new[0]["id"]), _row(new[2])]


# Kind 3. "Bookings whose day is closed or outside the period are dropped. They are not in the output and get in nobody's way."
def _make_dropped(data, rng, day, gap):
    days = _open_days(data)
    before = [(d, _plus(d, -1), 1380, 30) for d in days if not _is_open(data, _plus(d, -1))]
    after = [(d, _plus(d, 1), 0, 1410) for d in days if not _is_open(data, _plus(d, 1))]
    kept, dropped, begin, start = rng.choice(before + after)
    make = rng.choice([lambda *a: _once(rng, *a), lambda *a: _moved(rng, kept, *a)])
    return [make(dropped, _clock(begin), 180, 9), _once(rng, kept, _clock(start), 60, rng.randint(1, 8))]


def _effect_dropped(new):
    return [_row(new[1])]


# Kind 3. "Skipped dates remain dates of the series and are among the `times`." "A date that is in `skip` and in `moves` is skipped."
def _make_skipped(data, rng, day, gap):
    first, start = _plus(day, -1), _clock(rng.randint(0, 1439))
    moves = [{"date": first, "to_date": rng.choice(_open_days(data)), "to_start": _clock(rng.randint(0, 1439))}]
    return [_new(day, start, 30, rng.randint(1, 9), first=first, repeat="weekly", weekdays=rng.sample(range(1, 8), 7),
                 times=2, skip=[first], moves=rng.choice([[], moves]))]


def _effect_skipped(new):
    return [(new[0]["id"], _plus(new[0]["first"], 1), new[0]["start"], None)]


# Kind 3. "only days before `stop` are dates of the series": with a date on every day and `stop` a day after `first`, one is left.
def _make_stop(data, rng, day, gap):
    return [_new(day, _clock(rng.randint(0, 1439)), 30, rng.randint(1, 9), repeat="weekly",
                 weekdays=rng.sample(range(1, 8), 7), times=rng.choice([None, 2, 9]), stop=_plus(day, 1))]


def _effect_stop(new):
    return [_row(new[0])]


# Kind 3. "it is held on `to_date` at `to_start` instead", "The new day doesn't have to be before `stop`", "The day of a booking
# is the day on which it starts, after any move": only the new day has to be open and in the period.
def _make_moved_in(data, rng, day, gap):
    origin = rng.choice([_plus(data["from"], -rng.randint(1, 40)), _plus(data["to"], rng.randint(1, 40)),
                         _plus(data["to"], rng.randint(1, 9)), *data["closed"][:2]])
    series = _moved(rng, origin, day, _clock(rng.randint(0, 1439)), 45, rng.randint(1, 9))
    return [series | {"stop": rng.choice([None, _plus(origin, 1)]), "times": 1}]


def _effect_moved_in(new):
    return [_row(new[0])]


# Kind 3. "In a month that has no such day, the series has no date", so that month takes none of the `times` either.
def _make_short_month(data, rng, day, gap):
    options = []
    for last in _open_days(data):
        d = _day(last)
        before = d.replace(day=1) - timedelta(1)
        if before.day < d.day:
            options.append((last, str((before.replace(day=1) - timedelta(1)).replace(day=d.day))))
    if not options:
        return None
    last, first = rng.choice(options)
    return [_new(first, _clock(rng.randint(0, 1439)), 30, rng.randint(1, 9), times=2, skip=[first])]


def _effect_short_month(new):
    # The second date: the same day of the month, two months after the first, which is skipped.
    first = _day(new[0]["first"])
    month = first.year * 12 + first.month + 1
    return [(new[0]["id"], str(date(month // 12, month % 12 + 1, first.day)), new[0]["start"], None)]


# Kind 3. "in the month of `first` and in every `every`-th month after that one": with the date in the month of `first`
# skipped and two `times`, the only booking is on the same day of the month, `every` months later.
def _make_month_step(data, rng, day, gap):
    every, last = rng.randint(1, 12), _day(day)
    month = last.year * 12 + last.month - 1 - every
    try:
        first = str(date(month // 12, month % 12 + 1, last.day))
    except ValueError:
        return None
    return [_new(first, _clock(rng.randint(0, 1439)), 30, rng.randint(1, 9), every=every, times=2, skip=[first])]


def _effect_month_step(new):
    first = _day(new[0]["first"])
    month = first.year * 12 + first.month - 1 + new[0]["every"]
    return [(new[0]["id"], str(date(month // 12, month % 12 + 1, first.day)), new[0]["start"], None)]


# Kind 3. "in the calendar week that holds `first` and in every `every`-th calendar week after that one. Calendar weeks run from
# Monday to Sunday. Days before `first` are not dates": with a weekday before that of `first`, the only date is in the
# `every`-th week after.
def _make_calendar_week(data, rng, day, gap):
    days = [d for d in _open_days(data) if _day(d).isoweekday() < 7]
    if not days:
        return None
    only = rng.choice(days)
    weekday, every = _day(only).isoweekday(), rng.choice([1, 2, 2, 3, 4])
    first = _plus(only, rng.choice([7, rng.randint(weekday + 1, 7)]) - weekday - 7 * every)
    return [_new(first, _clock(rng.randint(0, 1439)), 30, rng.randint(1, 9), repeat="weekly", every=every,
                 weekdays=[weekday], times=1)]


def _effect_calendar_week(new):
    first = _day(new[0]["first"])
    day = first + timedelta(new[0]["weekdays"][0] - first.isoweekday() + 7 * new[0]["every"])
    return [(new[0]["id"], str(day), new[0]["start"], None)]


ADDITIONS = {
    "gap kept": (_make_gap_kept, _effect_gap_kept),
    "gap short": (_make_gap_short, _effect_gap_short),
    "place": (_make_place, _effect_place),
    "priority": (_make_priority, _effect_priority),
    "moved later": (_make_moved_later, _effect_moved_later),
    "series date": (_make_series_date, _effect_series_date),
    "earliest": (_make_earliest, _effect_earliest),
    "refused": (_make_refused, _effect_refused),
    "dropped": (_make_dropped, _effect_dropped),
    "skipped": (_make_skipped, _effect_skipped),
    "stop": (_make_stop, _effect_stop),
    "moved in": (_make_moved_in, _effect_moved_in),
    "short month": (_make_short_month, _effect_short_month),
    "month step": (_make_month_step, _effect_month_step),
    "calendar week": (_make_calendar_week, _effect_calendar_week),
}


def _name(rng, used):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(2, 4)))
        if name not in used:
            used.add(name)
            return name


def _insert(rng, items, new):
    """Puts `new` into the list at random places, in their order."""
    places = sorted(rng.randint(0, len(items)) for _ in new)
    for i, (at, item) in enumerate(zip(places, new)):
        items.insert(at + i, item)


def _add(data, rng, kinds):
    """The input with as many of the additions as fit, and the additions left over."""
    changed, days, done, left, rooms, added = copy.deepcopy(data), _open_days(data), [], [], [], []
    used_rooms, used_ids = {room["name"] for room in data["rooms"]}, {s["id"] for s in data["series"]}
    for kind in kinds if days else []:
        gap = rng.choice([0, 1, 15, 45, 120])
        new = next(filter(None, (ADDITIONS[kind][0](data, rng, rng.choice(days), gap) for _ in range(6))), None)
        if new is None:
            continue
        if len(data["rooms"]) + len(rooms) == 10 or len(data["series"]) + len(added) + len(new) > 20:
            left.append(kind)
            continue
        trial = data | {"series": data["series"] + added + new}
        if not _allowed(trial):
            continue
        room = _name(rng, used_rooms)
        for series in new:
            series["id"], series["room"] = _name(rng, used_ids), room
        rooms.append({"name": room, "gap": gap})
        added += new
        done.append(kind)
    if not done:
        return None, left
    _insert(rng, changed["rooms"], rooms)
    _insert(rng, changed["series"], added)
    return ("added: " + ", ".join(done), changed), left


def _compare_added(name, data, output, changed, changed_output):
    old = {room["name"] for room in data["rooms"]}
    if [row for row in changed_output if row["room"] in old] != output:
        return "bookings in new rooms changed the entries of the other rooms"
    rooms = [room["name"] for room in changed["rooms"] if room["name"] not in old]
    for kind, room in zip(name.removeprefix("added: ").split(", "), rooms):
        effect = ADDITIONS[kind][1]([s for s in changed["series"] if s["room"] == room])
        # Entries with equal day and start: the effect lists the one considered first first.
        effect.sort(key=lambda row: row[1:3])
        got = [(r["series"], r["date"], r["start"], r["blocked_by"]) for r in changed_output if r["room"] == room]
        if got != effect:
            return f"added {kind}: the entries of the new room {room} are {got}, not {effect}"
    return None


# ---------------------------------------------------------------------------------------------------- changes of the input


def _allowed(data):
    """The limits of the spec on dates and sizes that a change may break."""
    dates = [data["from"], data["to"], *data["closed"]]
    for s in data["series"]:
        dates += [s["first"], *s["skip"], *([s["stop"]] if s["stop"] else [])]
        dates += [move[key] for move in s["moves"] for key in ("date", "to_date")]
        if len(s["skip"]) > 20 or len(s["moves"]) > 20 or (s["times"] or 1) > 200:
            return False
    low, high = min(dates), max(dates)
    return (low >= "2000-01-01" and high <= "2099-12-31" and (_day(high) - _day(low)).days <= 1000
            and (_day(data["to"]) - _day(data["from"])).days <= 61 and len(data["closed"]) <= 50)


def _key(row):
    return row["date"], row["start"], row["room"], row["series"]


def _of_room(output, room):
    return [row for row in output if row["room"] == room]


def _same_where_untouched(data, output, changed_output):
    """Kind 3. Rooms are independent: a room that still has the very same bookings has the very same entries."""
    for room in data["rooms"]:
        one, two = (_of_room(rows, room["name"]) for rows in (output, changed_output))
        if one != two and Counter(map(_key, one)) == Counter(map(_key, two)):
            return f"room {room['name']} has the same bookings but other entries"
    return None


# Kind 3, no effect. "`closed`, `skip` and `weekdays` are in no particular order"; rooms and moves are found by name and
# date; the place of a series counts only among equal priorities; "Entries in `skip` and `moves` for days that are not
# dates of the series have no effect."
def _change_no_effect(data, rng):
    for items in (data["closed"], data["rooms"]):
        rng.shuffle(items)
    lines = {}
    for s in data["series"]:
        lines.setdefault(s["priority"], []).append(s)
    turns = [s["priority"] for s in data["series"]]
    rng.shuffle(turns)
    data["series"] = [lines[priority].pop(0) for priority in turns]
    days = _open_days(data) or [data["from"]]
    for s in data["series"]:
        outside = [_plus(s["first"], -i) for i in (1, 7, 14)] + [_plus(s["first"], i) for i in range(1, 30)]
        outside += [_plus(day, i) for day in ([s["stop"]] if s["stop"] else []) for i in (0, 1, 7)] + days
        outside = [day for day in outside if not _fits(s, day)]
        for _ in range(3):
            day = rng.choice(outside) if outside else None
            if day and day not in s["skip"] and len(s["skip"]) < 20 and rng.random() < 0.5:
                s["skip"].append(day)
            day = rng.choice(outside) if outside else None
            if day and all(move["date"] != day for move in s["moves"]) and len(s["moves"]) < 20:
                s["moves"].append({"date": day, "to_date": rng.choice(days), "to_start": _clock(rng.randint(0, 1439))})
        for items in (s["weekdays"], s["skip"], s["moves"]):
            rng.shuffle(items)
    return data


def _compare_no_effect(data, output, changed, changed_output):
    return None if output == changed_output else "a change without effect changed the output"


# Kind 3, new names. Names only name: ids don't matter for any order, and names of rooms only for the order of entries
# with equal date and start.
def _change_renamed(data, rng):
    used = {s["id"] for s in data["series"]}
    ids = {s["id"]: _name(rng, used) for s in data["series"]}
    used = {room["name"] for room in data["rooms"]}
    names = {room["name"]: _name(rng, used) for room in data["rooms"]}
    for room in data["rooms"]:
        room["name"] = names[room["name"]]
    for s in data["series"]:
        s["id"], s["room"] = ids[s["id"]], names[s["room"]]
    return data


def _compare_renamed(data, output, changed, changed_output):
    ids = {a["id"]: b["id"] for a, b in zip(data["series"], changed["series"])} | {None: None}
    rooms = {a["name"]: b["name"] for a, b in zip(data["rooms"], changed["rooms"])}
    rows = [row | {"series": ids[row["series"]], "room": rooms[row["room"]], "blocked_by": ids[row["blocked_by"]]}
            for row in output]
    rows.sort(key=lambda row: (row["date"], row["start"], row["room"]))
    return None if rows == changed_output else "new names changed more than the names"


# Kind 3, a longer period. "`from` and `to` are the first and the last day of the period. Both belong to it": the bookings
# on the days of the old period stay.
def _change_longer(data, rng):
    room = 61 - (_day(data["to"]) - _day(data["from"])).days
    if room < 1:
        return None
    before = rng.randint(0, min(room, 7))
    data["from"] = _plus(data["from"], -before)
    data["to"] = _plus(data["to"], rng.randint(0 if before else 1, min(room - before, 7)) if room > before else 0)
    return data


def _compare_longer(data, output, changed, changed_output):
    kept = [row for row in changed_output if data["from"] <= row["date"] <= data["to"]]
    if Counter(map(_key, kept)) != Counter(map(_key, output)):
        return "a longer period changed the bookings on the old days"
    return _same_where_untouched(data, output, changed_output)


# Kind 3, a day closed. "Bookings whose day is closed [...] are dropped": those of that day, after any move, and no other.
def _change_closed(data, rng):
    days = [move[key] for s in data["series"] for move in s["moves"] for key in ("date", "to_date")]
    days = [day for day in days if _is_open(data, day)]
    every = _open_days(data)
    if not every:
        return None
    data["closed"].append(rng.choice(days if days and rng.random() < 0.7 else every))
    return data


def _compare_closed(data, output, changed, changed_output):
    day = changed["closed"][-1]
    if Counter(_key(r) for r in output if r["date"] != day) != Counter(map(_key, changed_output)):
        return f"closing {day} did not just drop the bookings of that day"
    # Kind 3. Refused bookings are no obstacle: where all of that day were refused, the rest stays as it is.
    for room in data["rooms"]:
        rows = _of_room(output, room["name"])
        if not any(r["granted"] for r in rows if r["date"] == day):
            if [r for r in rows if r["date"] != day] != _of_room(changed_output, room["name"]):
                return f"closing {day} dropped nothing granted in {room['name']} but changed its entries"
    return None


# Kind 3, a date skipped. "one booking for each of its dates, except for the dates in `skip`. Skipped dates remain dates of
# the series and are among the `times`": the booking of that date goes, and no other goes or comes.
def _change_skip(data, rng):
    done = False
    for s in data["series"]:
        days = [d for d in _open_days(data) if _fits(s, d)] + [move["date"] for move in s["moves"]] * 2
        days += [move["to_date"] for move in s["moves"]]
        days = [day for day in days if day not in s["skip"]]
        if days and len(s["skip"]) < 20:
            s["skip"].append(rng.choice(days))
            done = True
    return data if done else None


def _compare_skip(data, output, changed, changed_output):
    gone = {s["id"]: {new["skip"][-1]} if len(new["skip"]) > len(s["skip"]) else set()
            for s, new in zip(data["series"], changed["series"])}
    return _only_gone(data, output, changed_output, lambda s, origin: origin in gone[s["id"]], "a skipped date")


# Kind 3, an earlier end. "only days before `stop` are dates of the series": the bookings of dates from the new `stop` on
# go, and no other goes or comes.
def _change_stop(data, rng):
    done = False
    for s in data["series"]:
        days = [d for d in _open_days(data) + [move["date"] for move in s["moves"]] if _fits(s, d)]
        if days:
            s["stop"] = rng.choice(days)
            done = True
    return data if done else None


def _compare_stop(data, output, changed, changed_output):
    stops = {s["id"]: s["stop"] or "9999" for s in changed["series"]}
    return _only_gone(data, output, changed_output, lambda s, origin: origin >= stops[s["id"]], "an earlier stop")


def _only_gone(data, output, changed_output, is_gone, what):
    before, after = Counter(map(_key, output)), Counter(map(_key, changed_output))
    if after - before:
        return f"{what} brought new bookings"
    series = {s["id"]: s for s in data["series"]}
    for key, n in before.items():
        gone = {is_gone(series[key[3]], origin) for origin in _origins(series[key[3]], *key[:2])}
        if gone == {True} and after[key] or gone == {False} and after[key] != n:
            return f"{what} has the wrong effect on {key}"
    return _same_where_untouched(data, output, changed_output)


# Kind 3, an earlier `first`. A series has dates "in every `every`-th" week or month, counted from that of `first`, and
# `times` counts "from its earliest one": with `first` earlier by whole steps, or in the same calendar week, and `times`
# larger by the dates that come before, the dates from the old `first` on stay.
def _change_earlier(data, rng):
    done = False
    for s in data["series"]:
        if s["stop"] and s["stop"] <= s["first"]:
            continue
        old = _day(s["first"])
        if s["repeat"] == "weekly":
            steps, weekday = rng.choice([0, 0, 1, 2]), rng.randint(1, 7)
            if steps == 0:
                weekday = rng.randint(1, old.isoweekday())
            new = old + timedelta(weekday - old.isoweekday() - 7 * steps * s["every"])
            more = steps * len(s["weekdays"])
            more += sum(d < old.isoweekday() for d in s["weekdays"]) - sum(d < weekday for d in s["weekdays"])
        else:
            new, more = _months_before(old, s["every"]), 1
        if new is None or new == old or any(str(new) <= move["date"] < s["first"] for move in s["moves"]):
            continue
        earlier = s | {"first": str(new), "times": s["times"] and s["times"] + more}
        if _allowed(data | {"series": [*data["series"], earlier]}):
            s.update(earlier)
            done = True
    return data if done else None


def _months_before(day, every):
    """The same day of the month, the fewest steps of `every` months earlier that lead to a month with such a day."""
    month = day.year * 12 + day.month - 1
    for _ in range(4):
        month -= every
        try:
            return date(month // 12, month % 12 + 1, day.day)
        except ValueError:
            continue
    return None


def _compare_earlier(data, output, changed, changed_output):
    first = {s["id"]: s["first"] for s in data["series"]}
    start = {s["id"]: s["start"] for s in data["series"]}
    before, after = Counter(map(_key, output)), Counter(map(_key, changed_output))
    if before - after:
        return "an earlier first took bookings away"
    for day, at, _, name in after - before:
        if day >= first[name] or at != start[name]:
            return f"an earlier first gave {name} a new booking on {day} at {at}"
    return _same_where_untouched(data, output, changed_output)


# Kind 3, a date moved. "it is held on `to_date` at `to_start` instead", "moving doesn't change the dates of the series":
# for a series with a date on `first`, that booking changes its place and no other booking does.
def _change_move(data, rng):
    days, done = _open_days(data), False
    for s in data["series"]:
        first = s["first"]
        if not days or not _fits(s, first) or first in s["skip"] or len(s["moves"]) == 20:
            continue
        if any(move["date"] == first for move in s["moves"]):
            continue
        late = [day for day in days if s["stop"] and day >= s["stop"]]
        s["moves"].append({"date": first, "to_date": rng.choice(late or days), "to_start": _clock(rng.randint(0, 1439))})
        done = True
    return data if done else None


def _compare_move(data, output, changed, changed_output):
    expected = Counter(map(_key, output))
    for s, new in zip(data["series"], changed["series"]):
        if len(new["moves"]) > len(s["moves"]):
            if _is_open(data, s["first"]):
                expected[s["first"], s["start"], s["room"], s["id"]] -= 1
            expected[new["moves"][-1]["to_date"], new["moves"][-1]["to_start"], s["room"], s["id"]] += 1
    after = Counter(map(_key, changed_output))
    return None if all(after[key] == expected[key] for key in after | expected) else "a move did not just move one booking"


CHANGES = {
    "no effect": (_change_no_effect, _compare_no_effect),
    "renamed": (_change_renamed, _compare_renamed),
    "longer period": (_change_longer, _compare_longer),
    "day closed": (_change_closed, _compare_closed),
    "date skipped": (_change_skip, _compare_skip),
    "earlier stop": (_change_stop, _compare_stop),
    "earlier first": (_change_earlier, _compare_earlier),
    "first moved": (_change_move, _compare_move),
}


def changes(data, rng):
    kinds, found = rng.sample(list(ADDITIONS), len(ADDITIONS)), []
    for _ in range(2):
        added, kinds = _add(data, rng, kinds)
        if added:
            found.append(added)
    some = []
    for name in rng.sample(list(CHANGES), len(CHANGES)):
        changed = CHANGES[name][0](copy.deepcopy(data), rng) if len(some) < 4 else None
        if changed and changed != data and _allowed(changed):
            some.append((name, changed))
    return found + some


def compare(name, data, output, changed, changed_output):
    if name.startswith("added: "):
        return _compare_added(name, data, output, changed, changed_output)
    return CHANGES[name][1](data, output, changed, changed_output)
