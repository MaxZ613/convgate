"""Properties of a right answer. Each comment gives the kind (1 fact, 2 total, 3 known change) and the rule of the spec."""
import copy
from collections import Counter
from datetime import date, timedelta

KEYS = {"date", "start", "room", "series", "granted", "blocked_by"}
DAY = timedelta(days=1)
CYCLE = 10227  # days in 28 years, after which weekdays and leap years repeat (2000 to 2099)


# ---------------------------------------------------------------- small helpers

def _day(text):
    return date.fromisoformat(text)


def _minute(text):
    return int(text[:2]) * 60 + int(text[3:])


def _clock(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def _begin(row):
    return _day(row["date"]).toordinal() * 1440 + _minute(row["start"])


def _monday(day):
    return day - day.weekday() * DAY


def _months_on(day, months):
    month = day.year * 12 + day.month - 1 + months
    try:
        return date(month // 12, month % 12 + 1, day.day)
    except ValueError:
        return None


def _never(series, day):
    """Is this day (text) plainly no date of the series: before `first`, from `stop` on, or on another weekday or day?"""
    if day < series["first"] or series["stop"] and day >= series["stop"]:
        return True
    if series["repeat"] == "weekly":
        return _day(day).isoweekday() not in series["weekdays"]
    return day[8:] != series["first"][8:]


def _targets(series):
    return [(move["to_date"], move["to_start"]) for move in series["moves"]]


def _place(row):
    return row["date"], row["start"], row["room"]


# ---------------------------------------------------------------- facts about one output

def check(data, output):
    return (_shape(data, output) or _order(data, output) or _sources(data, output) or _spacing(data, output)
            or _granted_apart(data, output) or _blocker(data, output))


def _shape(data, output):
    # Kind 1. Output: a list of objects with exactly these keys; names occur in the input; a series keeps its room; the day
    # is in the period and not closed; `blocked_by` is null for a granted booking only.
    if type(output) is not list:
        return "not a list"
    series = {one["id"]: one for one in data["series"]}
    for i, row in enumerate(output):
        if type(row) is not dict or set(row) != KEYS:
            return f"entry {i}: not an object with the right keys"
        if any(type(row[key]) is not str for key in ("date", "start", "room", "series")):
            return f"entry {i}: date, start, room and series must be text"
        if row["series"] not in series or row["room"] != series[row["series"]]["room"]:
            return f"entry {i}: no such series in that room"
        if type(row["granted"]) is not bool or row["granted"] != (row["blocked_by"] is None):
            return f"entry {i}: granted and blocked_by don't fit"
        if row["blocked_by"] is not None and (type(row["blocked_by"]) is not str or row["blocked_by"] not in series):
            return f"entry {i}: blocked_by is not a series"
        if not data["from"] <= row["date"] <= data["to"] or row["date"] in data["closed"]:
            return f"entry {i}: the day is closed or outside the period"
    return None


def _order(data, output):
    # Kind 1. Output order: by date, start and room; equal ones as considered, so never a lower priority before a higher.
    priority = {one["id"]: one["priority"] for one in data["series"]}
    for i, (one, two) in enumerate(zip(output, output[1:])):
        if _place(one) > _place(two):
            return f"entries {i} and {i + 1} are in the wrong order"
        if _place(one) == _place(two) and priority[one["series"]] < priority[two["series"]]:
            return f"entries {i} and {i + 1}: equal ones not in the order considered"
    return None


def _sources(data, output):
    # Kind 1, bounds. Dates of a series, skipped and moved dates: a series has at most `times` bookings, and at one day and
    # start no more than there are moves to it, plus one if the day itself can be an unmoved date.
    for one in data["series"]:
        rows = Counter((row["date"], row["start"]) for row in output if row["series"] == one["id"])
        if one["times"] is not None and rows.total() > one["times"]:
            return f"series {one['id']}: more than {one['times']} bookings"
        gone = {*one["skip"], *(move["date"] for move in one["moves"])}
        for (day, start), count in rows.items():
            most = sum((move["to_date"], move["to_start"]) == (day, start) and move["date"] not in one["skip"]
                       and not _never(one, move["date"]) for move in one["moves"])
            most += start == one["start"] and day not in gone and not _never(one, day)
            if count > most:
                return f"series {one['id']}: {count} bookings on {day} at {start}, at most {most} possible"
    return None


def _spacing(data, output):
    # Kind 1, bound. Dates of a series: bookings that no move explains and that lie in different calendar weeks (months) are
    # at least `every` weeks (months) apart.
    for one in data["series"]:
        targets = _targets(one)
        days = [_day(row["date"]) for row in output
                if row["series"] == one["id"] and (row["date"], row["start"]) not in targets]
        if one["repeat"] == "weekly":
            units = [_monday(day).toordinal() // 7 for day in days]
        else:
            units = [day.year * 12 + day.month for day in days]
        if any(0 < later - earlier < one["every"] for earlier, later in zip(units, units[1:])):
            return f"series {one['id']}: dates closer than every {one['every']}"
    return None


def _spans(data, output):
    minutes = {one["id"]: one["minutes"] for one in data["series"]}
    return [(row, _begin(row), _begin(row) + minutes[row["series"]]) for row in output]


def _granted_apart(data, output):
    # Kind 1. Who gets the room: two granted bookings of a room don't overlap and have at least `gap` minutes between them.
    gaps = {room["name"]: room["gap"] for room in data["rooms"]}
    last = {}
    for row, begin, end in _spans(data, output):
        if row["granted"]:
            if row["room"] in last and last[row["room"]] + gaps[row["room"]] > begin:
                return f"two granted bookings clash in {row['room']} on {row['date']} at {row['start']}"
            last[row["room"]] = end
    return None


def _blocker(data, output):
    # Kind 1. Output, `blocked_by`: the named series has a granted booking in that room that clashes with the refused one,
    # and its priority is not lower.
    gaps = {room["name"]: room["gap"] for room in data["rooms"]}
    priority = {one["id"]: one["priority"] for one in data["series"]}
    spans = _spans(data, output)
    granted = [span for span in spans if span[0]["granted"]]
    for row, begin, end in spans:
        if row["granted"]:
            continue
        gap, name = gaps[row["room"]], row["blocked_by"]
        if priority[name] < priority[row["series"]]:
            return f"{row['series']} on {row['date']} is blocked by a lower priority"
        if not any(other["series"] == name and other["room"] == row["room"] and begin < until + gap and since < end + gap
                   for other, since, until in granted):
            return f"{row['series']} on {row['date']} doesn't clash with a granted booking of {name}"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    makers = [("no effect", _no_effect), ("restated", _restated), ("cut", _cut), ("edited", _edited), ("added", _added)]
    found = []
    for name, make in rng.sample(makers, 4):
        changed = make(copy.deepcopy(data), rng)
        if changed is not None and changed != data and _fits(changed):
            found.append((name, changed))
    return found[:3]


def compare(name, data, output, changed, changed_output):
    return {"no effect": _same, "restated": _same_restated, "cut": _same_cut, "edited": _same_edited,
            "added": _same_added}[name](data, output, changed, changed_output)


def _all_dates(data):
    found = [data["from"], data["to"], *data["closed"]]
    for one in data["series"]:
        found += [one["first"], *one["skip"], *([one["stop"]] if one["stop"] else [])]
        found += [move[key] for move in one["moves"] for key in ("date", "to_date")]
    return found


def _fits(data):
    """Do the dates stay in 2000 to 2099 and at most 1000 days apart?"""
    low, high = min(_all_dates(data)), max(_all_dates(data))
    return low >= "2000-01-01" and high <= "2099-12-31" and (_day(high) - _day(low)).days <= 1000


def _room_for(data, one, new):
    """Would the dates still fit with this day added?"""
    if not 2000 <= new.year <= 2099:
        return False
    days = [*map(_day, _all_dates(data)), new]
    return (max(days) - min(days)).days <= 1000


def _new_name(rng, taken):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(4))
        if name not in taken:
            return name


def _period(data):
    begin = _day(data["from"])
    return [(begin + i * DAY).isoformat() for i in range((_day(data["to"]) - begin).days + 1)]


def _any_time(rng):
    return _clock(rng.randrange(1440))


# ---- "no effect": every edit below leaves the answer as it is

def _no_effect(data, rng):
    for edit in (_step_back, _same_week, _open_end, _stray, _skipped_and_moved, _priorities, _dropped, _shuffled):
        edit(data, rng)
    return data


def _same(data, output, changed, changed_output):
    # Kind 3. The edits of _no_effect, each with its rule, change nothing.
    return None if output == changed_output else "a change without effect changed the answer"


def _step_back(data, rng):
    # Kind 3. Dates of a series, `skip`: starting one step earlier adds dates before the old ones. They are all skipped, and
    # `times` grows by their number.
    for one in data["series"]:
        if rng.random() < 0.5:
            continue
        first = _day(one["first"])
        if one["repeat"] == "weekly":
            new = first - 7 * one["every"] * DAY
            week = _monday(new)
            added = [week + (n - 1) * DAY + (7 * one["every"] * DAY if n < first.isoweekday() else 0 * DAY)
                     for n in one["weekdays"]]
        else:
            new = next((day for k in range(1, 5) if (day := _months_on(first, -k * one["every"]))), None)
            added = [new]
        if new is None or not _room_for(data, one, new):
            continue
        skip = sorted({*one["skip"], *(day.isoformat() for day in added)})
        times = one["times"] and one["times"] + len(added)
        if len(skip) <= 20 and (times is None or times <= 200):
            one.update(first=new.isoformat(), skip=skip, times=times)


def _same_week(data, rng):
    # Kind 3. Weekly series count calendar weeks: `first` may be any day of its week if no weekday of the series lies between.
    for one in data["series"]:
        first = _day(one["first"])
        if one["repeat"] == "weekly":
            days = [_monday(first) + i * DAY for i in range(7)]
            days = [day for day in days if day != first and _room_for(data, one, day)
                    and not any(min(day, first) <= other < max(day, first) and other.isoweekday() in one["weekdays"]
                                for other in days)]
            if days:
                one["first"] = rng.choice(days).isoformat()


def _open_end(data, rng):
    # Kind 3. `stop` and `times`: an end after the period and after every moved date changes nothing.
    for one in data["series"]:
        last = _day(max(data["to"], one["first"], *(move["date"] for move in one["moves"])))
        if one["stop"] is None and rng.random() < 0.5 and _room_for(data, one, last + DAY):
            one["stop"] = (last + DAY).isoformat()
        elif one["stop"] and one["stop"] > last.isoformat():
            one["stop"] = None
        if one["times"] is None and (last - _day(one["first"])).days < 199 and rng.random() < 0.5:
            one["times"] = 200


def _stray(data, rng):
    # Kind 3. Entries in `skip` and `moves` for days that are not dates of the series have no effect.
    period = _period(data)
    for one in data["series"]:
        days = [*(move["to_date"] for move in one["moves"]), *([one["stop"]] if one["stop"] else []),
                (_day(one["first"]) - DAY).isoformat(), *rng.sample(period, min(4, len(period)))]
        days = [day for day in dict.fromkeys(days) if _never(one, day) and _room_for(data, one, _day(day))]
        dates = {move["date"] for move in one["moves"]}
        for day in days:
            if rng.random() < 0.4 and day not in one["skip"] and len(one["skip"]) < 20:
                one["skip"].append(day)
            elif rng.random() < 0.4 and day not in dates and len(one["moves"]) < 20:
                one["moves"].append({"date": day, "to_date": rng.choice(period), "to_start": _any_time(rng)})


def _skipped_and_moved(data, rng):
    # Kind 3. A date that is in `skip` and in `moves` is skipped: a move for a skipped date has no effect.
    period = _period(data)
    for one in data["series"]:
        dates = {move["date"] for move in one["moves"]}
        for day in one["skip"]:
            if day not in dates and len(one["moves"]) < 20 and rng.random() < 0.6:
                one["moves"].append({"date": day, "to_date": rng.choice(period), "to_start": _any_time(rng)})


def _priorities(data, rng):
    # Kind 3. Order considered: only the order of the priorities counts. Of the series with one priority, the earlier ones may
    # get a higher one if none of them has moves. The place in `series` counts only for equal priorities.
    groups = []
    for level in sorted({one["priority"] for one in data["series"]}, reverse=True):
        block = [one for one in data["series"] if one["priority"] == level]
        cut = rng.randrange(len(block))
        if cut and not any(one["moves"] for one in block[:cut]):
            groups += [block[:cut], block[cut:]]
        else:
            groups.append(block)
    if len(groups) <= 9:
        for level, block in zip(sorted(rng.sample(range(1, 10), len(groups)), reverse=True), groups):
            for one in block:
                one["priority"] = level
    if rng.random() < 0.6:
        data["series"].sort(key=lambda one: -one["priority"])


def _dropped(data, rng):
    # Kind 3. Bookings whose day is closed or outside the period get in nobody's way: an added series with only such a booking
    # has no effect. Nor has a closed day outside the period or a room without series.
    before, after = _day(data["from"]) - DAY, _day(data["to"]) + DAY
    outside = [day for day in (before, after) if _room_for(data, None, day)]
    names = [one["id"] for one in data["series"]]
    for room in data["rooms"]:
        days = [*outside, *(_day(day) for day in data["closed"])]
        if not days or len(data["series"]) >= 20:
            break
        day = before if before in days and rng.random() < 0.5 else rng.choice(days)
        moved = rng.random() < 0.5
        origin = _day(rng.choice(_period(data))) if moved else day
        start = _clock(rng.randint(1200, 1439))
        names.append(_new_name(rng, names))
        data["series"].insert(rng.randint(0, len(data["series"])), {
            "id": names[-1], "room": room["name"], "priority": 9, "first": origin.isoformat(), "repeat": "weekly",
            "every": 1, "weekdays": [origin.isoweekday()], "times": 1, "stop": None, "start": start, "minutes": 1440,
            "skip": [], "moves": [{"date": origin.isoformat(), "to_date": day.isoformat(), "to_start": start}] * moved,
        })
    if outside and len(data["closed"]) < 50:
        day = rng.choice(outside).isoformat()
        if day not in data["closed"]:
            data["closed"].append(day)
    if len(data["rooms"]) < 10:
        data["rooms"].append({"name": _new_name(rng, [room["name"] for room in data["rooms"]]), "gap": 120})


def _shuffled(data, rng):
    # Kind 3. `closed`, `skip` and `weekdays` are in no particular order; nor does the order of `rooms` and `moves` count.
    for items in (data["closed"], data["rooms"], *(one[key] for one in data["series"] for key in ("skip", "weekdays", "moves"))):
        rng.shuffle(items)


# ---- "restated": other ids, other days, other times of day

def _mirror(name):
    return "".join(chr(219 - ord(letter)) for letter in name)


def _restated(data, rng):
    if not data["series"]:
        return None
    low, high = _day(min(_all_dates(data))), _day(max(_all_dates(data)))
    shifts = [CYCLE, -CYCLE]
    if all(one["repeat"] == "weekly" for one in data["series"]):
        shifts = [7 * rng.randint(-60, 60) for _ in range(3)]
    shifts = [n for n in shifts if date(2000, 1, 1).toordinal() <= low.toordinal() + n
              and high.toordinal() + n <= date(2099, 12, 31).toordinal()]
    days = rng.choice(shifts or [0]) * DAY
    starts = [_minute(start) for one in data["series"]
              for start in (one["start"], *(move["to_start"] for move in one["moves"]))]
    minutes = rng.randint(-min(starts), 1439 - max(starts))

    def on(text):
        return text and (_day(text) + days).isoformat()

    def later(text):
        return _clock(_minute(text) + minutes)

    data.update({"from": on(data["from"]), "to": on(data["to"]), "closed": [on(day) for day in data["closed"]]})
    for one in data["series"]:
        one.update(id=_mirror(one["id"]), first=on(one["first"]), stop=on(one["stop"]), start=later(one["start"]),
                   skip=[on(day) for day in one["skip"]],
                   moves=[{"date": on(move["date"]), "to_date": on(move["to_date"]), "to_start": later(move["to_start"])}
                          for move in one["moves"]])
    return data


def _same_restated(data, output, changed, changed_output):
    # Kind 3. Ids are only names. Weekly rules repeat after whole weeks, all calendar rules after 28 years. A later start for
    # every booking keeps all distances. So the answer has the same shift and names, and is the same otherwise.
    days = _day(changed["from"]) - _day(data["from"])
    minutes = _minute(changed["series"][0]["start"]) - _minute(data["series"][0]["start"])
    expected = [row | {"date": (_day(row["date"]) + days).isoformat(), "start": _clock(_minute(row["start"]) + minutes),
                       "series": _mirror(row["series"]), "blocked_by": row["blocked_by"] and _mirror(row["blocked_by"])}
                for row in output]
    return None if expected == changed_output else "other ids, days and times of day changed more than those"


# ---- "cut": a series is written as two, one after the other

def _cut(data, rng):
    whole, names, any_cut = data["series"], [one["id"] for one in data["series"]], False
    data["series"] = []
    for i, one in enumerate(whole):
        parts = None
        if len(data["series"]) + len(whole) - i < 20 and rng.random() < 0.8:
            parts = _two_parts(one, data, rng, _new_name(rng, names))
        if parts:
            names.append(parts[1]["id"])
            any_cut = True
        data["series"] += parts or [one]
    return data if any_cut else None


def _two_parts(one, data, rng, name):
    first, every, options = _day(one["first"]), one["every"], []
    for step in range(1, 40):
        if one["repeat"] == "weekly":
            day = _monday(first) + 7 * every * step * DAY
            before = sum(n >= first.isoweekday() for n in one["weekdays"]) + (step - 1) * len(one["weekdays"])
        else:
            day = _months_on(first, every * step)
            before = step if first.day <= 28 else None
        if day is None or one["times"] and (before is None or before >= one["times"]):
            continue
        if day.isoformat() > data["to"]:
            break
        options.append((day, before))
    inside = [option for option in options if option[0].isoformat() > data["from"]]
    if not options:
        return None
    day, before = rng.choice(inside or options)
    text = day.isoformat()
    early, late = copy.deepcopy(one), copy.deepcopy(one)
    late.update(id=name, first=text, times=one["times"] and one["times"] - before)
    if before and before <= 200 and rng.random() < 0.4:
        early["times"] = before
    else:
        early["stop"] = min(text, one["stop"] or text)
    for part, keep in ((early, lambda other: other < text), (late, lambda other: other >= text)):
        part["skip"] = [other for other in one["skip"] if keep(other)]
        part["moves"] = [move for move in one["moves"] if keep(move["date"])]
    return [early, late]


def _same_cut(data, output, changed, changed_output):
    # Kind 3. Dates of a series, `stop`, `times`, order considered: a series ended at one of its weeks (months) and continued
    # from there by a series right behind it, with the rest of `times`, has the same dates in the same order.
    old, names = {one["id"] for one in data["series"]}, {None: None}
    for one in changed["series"]:
        if one["id"] in old:
            owner = one["id"]
        names[one["id"]] = owner
    joined = [row | {"series": names[row["series"]], "blocked_by": names[row["blocked_by"]]} for row in changed_output]
    return None if joined == output else "a series written as two parts gives another answer"


# ---- "edited": days closed, a shorter period, dates skipped or moved

def _likely_days(one, data):
    """Days of the period on which a skip or a booking may matter. Only picks where to look."""
    first = _day(one["first"])
    days = [day for day in _period(data) if day not in data["closed"] and not _never(one, day)]
    if one["repeat"] == "weekly":
        return [day for day in days if (_monday(_day(day)) - _monday(first)).days // 7 % one["every"] == 0]
    return days


def _edited(data, rng):
    period = _period(data)
    for one in data["series"]:
        used = {*one["skip"], *(move[key] for move in one["moves"] for key in ("date", "to_date"))}
        days = [day for day in _likely_days(one, data) if day not in used]
        if not days or rng.random() < 0.2:
            continue
        day = rng.choice(days)
        if rng.random() < 0.4:
            if len(one["skip"]) < 20:
                one["skip"].append(day)
        elif len(one["moves"]) < 20:
            targets = [day, rng.choice(period), rng.choice(period), *one["skip"], *(move["date"] for move in one["moves"])]
            targets += [other for other in period if one["stop"] and other >= one["stop"]]
            one["moves"].append({"date": day, "to_date": rng.choice(targets), "to_start": _any_time(rng)})
    if len(data["closed"]) < 50 and rng.random() < 0.5:
        day = rng.choice(period)
        if day not in data["closed"]:
            data["closed"].append(day)
    if len(period) > 2 and rng.random() < 0.6:
        cut = rng.randint(1, (len(period) + 1) // 2)
        data.update({"from": period[cut]} if rng.random() < 0.7 else {"to": period[-1 - cut]})
    return data


def _same_edited(data, output, changed, changed_output):
    # Kind 3, on which bookings are listed, not on who gets the room. A newly skipped date loses its booking, a newly moved
    # one has it at the new day and start, and both stay dates of the series. A closed day or a shorter period drops the
    # bookings of those days. All other bookings stay.
    rows = [(row["date"], row["start"], row["room"], row["series"]) for row in output]
    for old, new in zip(data["series"], changed["series"]):
        for day in new["skip"][len(old["skip"]):]:
            rows = [row for row in rows if (row[3], row[0]) != (old["id"], day)]
        for move in new["moves"][len(old["moves"]):]:
            rows = [(move["to_date"], move["to_start"], *row[2:]) if (row[3], row[0]) == (old["id"], move["date"]) else row
                    for row in rows]
    rows = [row for row in rows if changed["from"] <= row[0] <= changed["to"] and row[0] not in changed["closed"]]
    found = [(row["date"], row["start"], row["room"], row["series"]) for row in changed_output]
    return None if sorted(rows) == sorted(found) else "skipping, moving, closing or a shorter period changed other bookings"


# ---- "added": in each room one booking that is considered last, and a new room with one series

def _added(data, rng):
    names, period = [one["id"] for one in data["series"]], _period(data)
    for room in data["rooms"]:
        users = [one for one in data["series"] if one["room"] == room["name"] and one["id"] in names]
        spots = [(day, one["start"]) for one in users for day in _likely_days(one, data)]
        spots += [spot for one in users for spot in _targets(one) if spot[0] in period and spot[0] not in data["closed"]]
        if not spots or len(data["series"]) >= 19:
            continue
        level = min(one["priority"] for one in users)
        lowest = [one for one in users if one["priority"] == level]
        quiet = not any(one["moves"] for one in lowest)
        day, start = rng.choice(spots)
        if quiet and rng.random() < 0.7:  # prefer a booking of the same priority
            day, start = rng.choice([(day, one["start"]) for one in lowest for day in _likely_days(one, data)] or [(day, start)])
        moved = not quiet or rng.random() < 0.8
        origin = _day(day)
        if moved and rng.random() < 0.6:
            other = rng.choice([_day(data["from"]) - rng.randint(1, 20) * DAY, _day(data["to"]) + rng.randint(1, 20) * DAY,
                                _day(rng.choice(period))])
            origin = other if _room_for(data, None, other) else origin
        one = _single(_new_name(rng, names), room["name"], level, origin, start, rng.choice([1440, 1440, rng.randint(1, 600)]),
                      rng)
        if moved:
            one["moves"] = [{"date": origin.isoformat(), "to_date": day, "to_start": start}]
            if origin.isoformat() != day:
                one["start"] = _any_time(rng)
        names.append(one["id"])
        data["series"].insert(0 if moved and quiet else len(data["series"]), one)
    free = [day for day in period if day not in data["closed"]]
    if free and len(data["rooms"]) < 10 and len(data["series"]) < 20:
        day, start = rng.choice(free), rng.randint(30, 1439)
        room = {"name": _new_name(rng, [room["name"] for room in data["rooms"]]), "gap": rng.choice([0, 15, 120])}
        origin = _day(day) - rng.randint(0, 9) * DAY
        if _room_for(data, None, origin) and _room_for(data, None, origin + 7 * DAY):
            one = _single(_new_name(rng, names), room["name"], rng.randint(1, 9), origin, _any_time(rng), 60, rng)
            one.update(times=2, stop=None, repeat="weekly", every=1, weekdays=[origin.isoweekday()])
            one["moves"] = [{"date": origin.isoformat(), "to_date": day, "to_start": _clock(start)},
                            {"date": (origin + 7 * DAY).isoformat(), "to_date": day,
                             "to_start": _clock(start - rng.randint(1, 30))}]
            data["rooms"].append(room)
            data["series"].append(one)
    return data if len(data["series"]) > 0 else None


def _single(name, room, priority, day, start, minutes, rng):
    """A series with one date."""
    weekly = rng.random() < 0.7
    return {"id": name, "room": room, "priority": priority, "first": day.isoformat(),
            "repeat": "weekly" if weekly else "monthly", "every": rng.randint(1, 3),
            "weekdays": [day.isoweekday()] if weekly else [], "times": 1, "stop": None, "start": start, "minutes": minutes,
            "skip": [], "moves": []}


def _same_added(data, output, changed, changed_output):
    old = {one["id"] for one in data["series"]}
    rooms = {room["name"] for room in data["rooms"]}
    # Kind 3. Order considered: the added booking of a room comes last (lowest priority there; moved, or last in `series`), and
    # other rooms don't matter. So no other booking changes.
    if [row for row in changed_output if row["series"] in old] != output:
        return "a booking considered last, or in another room, changed the others"
    for one in changed["series"]:
        if one["id"] in old:
            continue
        rows = [(i, row) for i, row in enumerate(changed_output) if row["series"] == one["id"]]
        if one["room"] in rooms:
            # Kind 3. The added date gives one booking, listed behind those with the same day, start and room. If it starts
            # together with a granted booking, it clashes with that one and with none that starts earlier.
            day, start = _targets(one)[0] if one["moves"] else (one["first"], one["start"])
            if len(rows) != 1 or (rows[0][1]["date"], rows[0][1]["start"]) != (day, start):
                return "the added booking is missing or at another time"
            i, row = rows[0]
            if i + 1 < len(changed_output) and _place(changed_output[i + 1]) == _place(row):
                return "the added booking is not behind its equals"
            twin = [other for other in output if _place(other) == _place(row) and other["granted"]]
            if twin and row["blocked_by"] != twin[0]["series"]:
                return "the added booking is not blocked by the granted one it starts with"
        else:
            # Kind 3. Within one series, by series date: of its two moved bookings that overlap, alone in a new room, the one
            # with the earlier series date is granted and blocks the other, which starts earlier.
            (day, late), (_, early) = _targets(one)
            if [(row["date"], row["start"], row["blocked_by"]) for _, row in rows] != [(day, early, one["id"]), (day, late, None)]:
                return "of two moved dates of the added series, the earlier one is not granted first"
    return None
