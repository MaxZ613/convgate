"""Properties of a right departure board. The kinds 1, 2 and 3 are those of the brief."""
import copy
import re
from datetime import date, timedelta

NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
KEYS = {"line", "trip", "day", "planned", "expected"}
DAY = 1440
LATEST = 1799  # 29:59
FIRST_DAY, LAST_DAY = date(2000, 1, 1), date(2099, 12, 31)
MOST = {"calendars": 20, "exceptions": 100, "holidays": 50, "trips": 50, "updates": 100}


# Times. A moment is a count of minutes, the same count for every input.

def _minutes(text):
    return int(text[:2]) * 60 + int(text[3:])


def _text(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _start(day):
    return date.fromisoformat(day).toordinal() * DAY


def _now(data):
    return _start(data["now"][:10]) + _minutes(data["now"][11:])


def _now_text(moment):
    return f"{date.fromordinal(moment // DAY)} {_text(moment % DAY)}"


def _near(data):
    """Yesterday, today and tomorrow. Service times end at 29:59, delays at 600 and the board at 1440 minutes, so no
    other service day can have a departure on the board."""
    today = date.fromisoformat(data["now"][:10])
    return [str(today + timedelta(n)) for n in (-1, 0, 1)]


def _moment(data, row):
    """When the row leaves, read off the output: the board spans at most a day, so a clock time is one moment on it."""
    now = _now(data)
    shown = row["planned"] if row["expected"] is None else row["expected"]
    return now + 1 + (_minutes(shown) - now - 1) % DAY


def _planned(data, row):
    """The planned moment, read off the output: a departure is less than a day late."""
    if row["expected"] is None:
        return _moment(data, row)
    return _moment(data, row) - (_minutes(row["expected"]) - _minutes(row["planned"])) % DAY


# One output

def check(data, output):
    # Kind 1, shape ("Output": a list of objects with exactly these keys; times from 00:00 to 23:59; integers).
    if type(output) is not list:
        return "not a list"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(row["line"]) is not int or type(row["trip"]) is not str:
            return "a line is not an integer or a trip is not a string"
        if not _is_day(row["day"]):
            return "a day is not a day"
        if not _is_clock(row["planned"]) or not (row["expected"] is None or _is_clock(row["expected"])):
            return "a time is not a time of day"

    trips = {trip["id"]: trip for trip in data["trips"]}
    lines = {trip["line"] for trip in data["trips"]}
    end = _now(data) + data["within"]
    shown, lateness, before, previous = {}, {}, None, {}
    for row in output:
        # Kind 1, names that occur in the input ("Output": line and trip of a departure).
        if row["trip"] not in trips or row["line"] not in lines:
            return "a trip or line is not in the input"
        # Kind 1, bound ("The board": later than now and at most `within` minutes after it).
        if _moment(data, row) > end:
            return "a departure is outside the time of the board"
        # Kind 1, bound ("Departures": never expected before the planned time; "Sizes": a delay is at most 600).
        late = None if row["expected"] is None else (_minutes(row["expected"]) - _minutes(row["planned"])) % DAY
        if late is not None and late > 600:
            return "a departure is expected before its planned time, or more than 600 minutes after it"
        # Kind 1, bound ("Service days", "Departures": service times count from the start of the service day, and a trip
        # departs from `first` to `last`).
        trip, planned = trips[row["trip"]], _planned(data, row)
        if not _minutes(trip["first"]) <= planned - _start(row["day"]) <= _minutes(trip["last"]):
            return "a departure is planned outside the service times of its trip on its service day"
        # Kind 1, entries of one output against each other ("Departures": an update applies to all departures of its trip
        # on the service day).
        key = row["trip"], row["day"]
        if lateness.setdefault(key, late) != late:
            return "departures of one trip and service day are not equally late or cancelled"
        # Kind 1, bound ("Departures": a trip departs every `every` minutes).
        if key in previous and planned - previous[key] < trip["every"]:
            return "two departures of a trip are closer together than `every`"
        previous[key] = planned
        # Kind 1, order and no repeats ("The board": planned time, line, trip id, service day).
        place = planned, row["line"], row["trip"], row["day"]
        if before is not None and place <= before:
            return "the board is not in order, or repeats a departure"
        before = place
        # Kind 1, bound ("The board": of each line at most `per_line` that are not cancelled).
        if late is not None:
            shown[row["line"]] = shown.get(row["line"], 0) + 1
            if shown[row["line"]] > data["per_line"]:
                return "a line has more than `per_line` departures that are not cancelled"
    return None


def _is_clock(value):
    return type(value) is str and re.fullmatch("([01][0-9]|2[0-3]):[0-5][0-9]", value) is not None


def _is_day(value):
    if type(value) is not str or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


# Changed inputs

def changes(data, rng):
    made = [("same", _same(data, rng)), ("moved", _moved(data, rng))]
    others = [("per_line", _per_line), ("window", _window), ("cancelled", _cancelled), ("exception", _exception),
              ("later", _later), ("split", _split)]
    rng.shuffle(others)
    for name, change in others:
        changed = change(data, rng)
        if changed is not None and len(made) < 4:
            made.append((name, changed))
    return made


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


# "same". Kind 3: every step changes only what the spec gives no effect, so the board stays the same.

def _same(data, rng):
    changed = copy.deepcopy(data)
    for step in (_other_days, _other_weekdays, _other_periods, _other_updates, _other_trips, _idle_trip, _other_order):
        step(changed, rng)
    return changed


def _compare_same(data, output, changed, changed_output):
    return None if output == changed_output else "the board changed, though nothing that matters did"


def _other_days(data, rng):
    """Kind 3, no effect ("Service days", "Departures"): exceptions, holidays and updates hold for their own day only, and
    these days have no departure on the board."""
    today = date.fromisoformat(data["now"][:10])
    days = [str(today + timedelta(n)) for n in (-7, -3, -2, 2, 3, 7)]
    calendars, trips = [c["id"] for c in data["calendars"]], [t["id"] for t in data["trips"]]
    for _ in range(4):
        day = rng.choice(days)
        if day in data["holidays"]:
            data["holidays"].remove(day)
        elif len(data["holidays"]) < MOST["holidays"] - 3:  # three are left for _other_weekdays
            data["holidays"].append(day)
        if calendars:
            _set(data["exceptions"], MOST["exceptions"], {"calendar": rng.choice(calendars), "day": rng.choice(days)},
                 "runs", rng.random() < 0.5)
        if trips:
            _set(data["updates"], MOST["updates"], {"trip": rng.choice(trips), "day": rng.choice(days)},
                 "delay", rng.choice([None, 600, rng.randint(1, 90)]))


def _set(items, most, key, field, value):
    """Sets the field of the item with this key, or adds the item if there is room. Says whether it did."""
    for item in items:
        if all(item[name] == key[name] for name in key):
            item[field] = value
            return True
    if len(items) >= most:
        return False
    items.append(key | {field: value})
    return True


def _weekday(day, holidays):
    return "sun" if day in holidays else NAMES[date.fromisoformat(day).weekday()]


def _other_weekdays(data, rng):
    """Kind 3, no effect ("Service days"): a holiday counts as a Sunday, so a day may become a holiday, or stop being one, if
    each calendar has the weekday it now counts as exactly when it had the one before. Weekdays that no day near now counts
    as don't matter. Nor do those of a day that has an exception, or lies outside the period."""
    near = _near(data)
    excepted = {(e["calendar"], e["day"]) for e in data["exceptions"]}
    before = {day: _weekday(day, data["holidays"]) for day in near}
    others = [day for day in data["holidays"] if day not in near]
    now_holidays = [day for day in near if day in data["holidays"]]
    for attempt in range(12):
        holidays = [day for day in near if rng.random() < 0.5] if attempt < 11 else now_holidays
        if len(others) + len(holidays) > MOST["holidays"]:
            continue
        after = {day: _weekday(day, holidays) for day in near}
        kept = [_kept_weekdays(calendar, near, excepted, before, after) for calendar in data["calendars"]]
        if None not in kept:
            break
    data["holidays"] = others + holidays
    for calendar, keep in zip(data["calendars"], kept):
        calendar["weekdays"] = [name for name in NAMES if keep.get(name, rng.random() < 0.5)]


def _kept_weekdays(calendar, near, excepted, before, after):
    """{weekday: whether the calendar must have it}, or None if one weekday would have to be both."""
    keep = {}
    for day in near:
        if (calendar["id"], day) not in excepted and calendar["from"] <= day <= calendar["to"]:
            has = before[day] in calendar["weekdays"]
            if keep.setdefault(after[day], has) != has:
                return None
    return keep


def _other_periods(data, rng):
    """Kind 3, no effect ("Service days"): the period includes both ends, and only which days near now it includes matters.
    It doesn't matter for a day that has an exception, or whose weekday the calendar doesn't have."""
    near = _near(data)
    today = date.fromisoformat(near[1])
    excepted = {(e["calendar"], e["day"]) for e in data["exceptions"]}
    starts = [str(max(today + timedelta(n), FIRST_DAY)) for n in (-rng.randint(3, 400), -2, -1, 0, 1, 2)]
    ends = [str(min(today + timedelta(n), LAST_DAY)) for n in (-2, -1, 0, 1, 2, rng.randint(3, 400))]
    for calendar in data["calendars"]:
        matter = [day for day in near if (calendar["id"], day) not in excepted
                  and _weekday(day, data["holidays"]) in calendar["weekdays"]]
        periods = [(start, end) for start in starts for end in ends if start <= end and all(
            (start <= day <= end) == (calendar["from"] <= day <= calendar["to"]) for day in matter)]
        if periods:
            calendar["from"], calendar["to"] = rng.choice(periods)


def _other_updates(data, rng):
    """Kind 3, no effect ("Departures"): an early departure is expected at its planned time, as is one without an update."""
    kept = []
    for update in data["updates"]:
        if update["delay"] is None or update["delay"] > 0:
            kept.append(update)
        elif rng.random() < 0.6:
            kept.append(update | {"delay": rng.choice([0, -1, -60, -rng.randint(2, 59)])})
    data["updates"][:] = kept
    taken = {(update["trip"], update["day"]) for update in kept}
    for trip in data["trips"]:
        for day in _near(data):
            if (trip["id"], day) not in taken and len(kept) < MOST["updates"] and rng.random() < 0.3:
                data["updates"].append({"trip": trip["id"], "day": day, "delay": rng.choice([0, -1, -rng.randint(2, 60)])})
                kept = data["updates"]


def _other_trips(data, rng):
    """Kind 3, no effect ("Departures"): the final departure is the latest one not after `last`, so `last` may be any time from
    that departure until just before the next would be. With a single departure, `every` may be anything longer than the
    service time."""
    for trip in data["trips"]:
        first, last = _minutes(trip["first"]), _minutes(trip["last"])
        final = last - (last - first) % trip["every"]
        latest = min(final + trip["every"] - 1, LATEST)
        last = rng.choice([final, final, latest, rng.randint(final, latest)])
        trip["last"] = _text(last)
        if final == first and last - first < DAY:
            trip["every"] = rng.randint(max(5, last - first + 1), DAY)


def _idle_trip(data, rng):
    """Kind 3, no effect ("Service days"): a calendar without weekdays and exceptions never runs, nor does its trip."""
    if len(data["calendars"]) >= MOST["calendars"] or len(data["trips"]) >= MOST["trips"]:
        return
    calendar = _new_id({c["id"] for c in data["calendars"]}, rng)
    today = date.fromisoformat(data["now"][:10])
    data["calendars"].append({"id": calendar, "weekdays": [], "from": str(today - timedelta(30)),
                              "to": str(today + timedelta(30))})
    line = rng.choice([trip["line"] for trip in data["trips"]] or [1])
    data["trips"].append({"id": _new_id({t["id"] for t in data["trips"]}, rng), "line": line, "calendar": calendar,
                          "first": "00:00", "last": "29:59", "every": rng.randint(20, 60)})


def _new_id(taken, rng):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 8)))
        if name not in taken:
            return name


def _other_order(data, rng):
    """Kind 3, no effect ("Input"): all lists are in no particular order."""
    for name in MOST:
        rng.shuffle(data[name])
    for calendar in data["calendars"]:
        rng.shuffle(calendar["weekdays"])


# "moved". Kind 3, a shift ("Service days": service times count from the start of the service day and go on past midnight).
# `now` and all service times move by the same minutes, and `now` and all days by the same whole weeks. So the board has the
# same departures, with their times and days moved.

def _moved(data, rng):
    changed = copy.deepcopy(data)
    now = _now(data)
    low = max([-_minutes(trip["first"]) for trip in data["trips"]], default=-600)
    high = min([LATEST - _minutes(trip["last"]) for trip in data["trips"]], default=600)
    over = [n for n in (-(now % DAY) - rng.randint(1, 60), DAY - now % DAY + rng.randint(0, 60)) if low <= n <= high]
    minutes = rng.choice(over) if over and rng.random() < 0.8 else rng.randint(low, high)
    start, end = date(2001, 1, 1).toordinal(), date(2098, 12, 31).toordinal()
    if not start <= (now + minutes) // DAY <= end:
        minutes = 0
    day = (now + minutes) // DAY
    if rng.random() < 0.5:
        month, number = rng.choice([(1, 1), (2, 28), (3, 1), (12, 31)])
        weeks = (date(rng.randint(2001, 2098), month, number).toordinal() - day) // 7
    else:
        weeks = rng.randint(-60, 60)
    weeks = max(-((day - start) // 7), min(weeks, (end - day) // 7))
    changed["now"] = _now_text(now + minutes + weeks * 7 * DAY)
    for trip in changed["trips"]:
        for name in ("first", "last"):
            trip[name] = _text(_minutes(trip[name]) + minutes)

    def move(text):
        return date.fromisoformat(text).toordinal() + weeks * 7

    # Days that would leave the years 2000 to 2099 are far from `now`, before and after.
    def allowed(text):
        return FIRST_DAY.toordinal() <= move(text) <= LAST_DAY.toordinal()

    for calendar in changed["calendars"]:
        for name in ("from", "to"):
            moved = max(FIRST_DAY.toordinal(), min(move(calendar[name]), LAST_DAY.toordinal()))
            calendar[name] = str(date.fromordinal(moved))
    changed["holidays"] = [str(date.fromordinal(move(day))) for day in data["holidays"] if allowed(day)]
    for name in ("exceptions", "updates"):
        changed[name] = [item | {"day": str(date.fromordinal(move(item["day"])))} for item in data[name] if allowed(item["day"])]
    return changed


def _compare_moved(data, output, changed, changed_output):
    if not data["trips"]:
        return None if output == changed_output else "the board changed, though there are no trips"
    minutes = _minutes(changed["trips"][0]["first"]) - _minutes(data["trips"][0]["first"])
    days = (_now(changed) - _now(data) - minutes) // DAY

    def clock(text):
        return None if text is None else _text((_minutes(text) + minutes) % DAY)

    moved = [row | {"day": str(date.fromisoformat(row["day"]) + timedelta(days)), "planned": clock(row["planned"]),
                    "expected": clock(row["expected"])} for row in output]
    return None if moved == changed_output else "the board did not move with the timetable and the time"


# For the changes below, line by line. `cut`: the board may have left out departures of the line because of `per_line`.

def _by_line(data, *outputs):
    for line in sorted({trip["line"] for trip in data["trips"]}):
        for cancelled in (False, True):
            yield line, cancelled, *([row for row in output if row["line"] == line and (row["expected"] is None) == cancelled]
                                     for output in outputs)


def _full(data, output):
    """The lines that have used up `per_line`."""
    lines = [row["line"] for row in output if row["expected"] is not None]
    return {line for line in lines if lines.count(line) >= data["per_line"]}


def _begins(rows, start, cut):
    """Whether `rows` is `start`, or if some were cut, begins with it."""
    return rows[: len(start)] == start if cut else rows == start


# "per_line". Kind 3 ("The board": the board keeps the first `per_line` departures of each line that are not cancelled, and all
# cancelled ones). With another `per_line`, the shorter list of a line is the start of the longer one.

def _per_line(data, rng):
    options = [n for n in (1, 2, data["per_line"] - 1, data["per_line"] + 1, 20, 20) if 1 <= n <= 20 and n != data["per_line"]]
    return copy.deepcopy(data) | {"per_line": rng.choice(options)}


def _compare_per_line(data, output, changed, changed_output):
    if changed["per_line"] < data["per_line"]:
        data, output, changed, changed_output = changed, changed_output, data, output
    for _, cancelled, few, many in _by_line(data, output, changed_output):
        if few != (many if cancelled else many[: data["per_line"]]):
            return "another `per_line` did more than make the list of a line longer or shorter"
    return None


# "window". Kind 3 ("The board": later than `now` and at most `within` minutes after it). A shorter board inside the time of the
# first one loses the departures outside its time, and only those. Lines that were cut may show later ones instead.

def _window(data, rng):
    now, end = _now(data), _now(data) + data["within"]
    if data["within"] < 2:
        return None
    # Any two moments would do. Those of the timetable are among them.
    delays = {(update["trip"], update["day"]): update["delay"] or 0 for update in data["updates"]}
    moments = []
    for trip in data["trips"]:
        for day in _near(data):
            start = _start(day) + max(0, delays.get((trip["id"], day), 0))
            times = range(start + _minutes(trip["first"]), start + _minutes(trip["last"]) + 1, trip["every"])
            moments += [moment for moment in times if now < moment < end]
    moments = sorted(set(moments)) or [rng.randint(now + 1, end - 1)]
    start, stop = now, end
    kind = rng.randrange(3)
    if kind != 0:
        start = rng.choice(moments[: len(moments) // 2 + 1])
    if kind != 1:
        stop = rng.choice([moment for moment in moments if moment > start] or [end])
    if start // DAY > date(2098, 12, 31).toordinal():
        return None
    return copy.deepcopy(data) | {"now": _now_text(start), "within": stop - start}


def _compare_window(data, output, changed, changed_output):
    start, stop = _now(changed), _now(changed) + changed["within"]
    left = [row for row in output if start < _moment(data, row) <= stop]
    full = _full(data, output)
    for line, cancelled, before, after in _by_line(data, left, changed_output):
        if not _begins(after, before, cut=line in full and not cancelled):
            return "a shorter board does not have the departures of its time"
    return None


# "cancelled". Kind 3 ("The board": a cancelled departure uses its planned time, is kept, and doesn't use up `per_line`; "Output":
# its `expected` is null). Departures that were not late are cancelled: they stay where they are, with null. Lines that were
# cut may show more.

def _cancelled(data, rng):
    late = {(u["trip"], u["day"]) for u in data["updates"] if u["delay"] is None or u["delay"] > 0}
    free = [(trip["id"], day) for trip in data["trips"] for day in _near(data) if (trip["id"], day) not in late]
    if not free:
        return None
    changed = copy.deepcopy(data)
    chosen = rng.sample(free, rng.randint((len(free) + 2) // 3, (len(free) + 1) // 2))
    done = [_set(changed["updates"], MOST["updates"], {"trip": trip, "day": day}, "delay", None) for trip, day in chosen]
    return changed if any(done) else None


def _compare_cancelled(data, output, changed, changed_output):
    def cancelled_in(some):
        return {(update["trip"], update["day"]) for update in some["updates"] if update["delay"] is None}

    new = cancelled_in(changed) - cancelled_in(data)
    wanted = [row | {"expected": None} if (row["trip"], row["day"]) in new else row for row in output]
    full = _full(data, output)
    for line, cancelled, before, after in _by_line(data, wanted, changed_output):
        if cancelled and line in full:
            shown = [row for row in after if (row["trip"], row["day"]) not in new or row in before]
            if shown != before:
                return "a cancelled departure is missing, or one is cancelled that should not be"
        elif not _begins(after, before, cut=line in full):
            return "cancelling some departures did not just turn them to null"
    return None


# "exception". Kind 3 ("Service days": an exception decides for its calendar and day alone). Some calendars get an exception for one
# day. If they don't run, exactly their departures of that service day are lost. If they run, none is lost and only theirs can be
# new. In both cases, lines that were cut may show more or fewer.

def _exception(data, rng):
    if not data["calendars"]:
        return None
    changed = copy.deepcopy(data)
    day, runs = rng.choice(_near(data)), rng.random() < 0.5
    names = [calendar["id"] for calendar in data["calendars"]]
    done = [_set(changed["exceptions"], MOST["exceptions"], {"calendar": name, "day": day}, "runs", runs)
            for name in rng.sample(names, (len(names) + 1) // 2)]
    return changed if any(done) else None


def _compare_exception(data, output, changed, changed_output):
    old = {(e["calendar"], e["day"]): e["runs"] for e in data["exceptions"]}
    new = {(e["calendar"], e["day"]): e["runs"] for e in changed["exceptions"]}
    touched = {key: runs for key, runs in new.items() if key not in old or old[key] != runs}
    calendars = {trip["id"]: trip["calendar"] for trip in data["trips"]}

    def rest(rows):
        return [row for row in rows if (calendars[row["trip"]], row["day"]) not in touched]

    if not any(touched.values()):
        full = _full(data, output)
        for line, cancelled, before, after in _by_line(data, output, changed_output):
            if not _begins(after, rest(before), cut=line in full and not cancelled):
                return "without some calendars on a day, the board did not just lose their departures of that day"
        return None
    full = _full(changed, changed_output)
    for line, cancelled, before, after in _by_line(data, output, changed_output):
        cut = line in full and not cancelled
        if not _begins(rest(before), rest(after), cut):
            return "with some calendars running on a day, departures of others changed"
        if not cut and any(row not in after for row in before):
            return "with some calendars running on a day, a departure was lost"
    return None


# "later". Kind 3, a shift ("Departures": a departure with a delay is expected that many minutes after its planned time). Some trips
# are planned earlier and are late by as much more. So they are expected when they were before, and only their planned times
# move. On a line where all trips move, the order and what `per_line` keeps stay the same too.

def _later(data, rng):
    near = _near(data)
    delays = {(update["trip"], update["day"]): update["delay"] for update in data["updates"]}
    minutes = rng.choice([rng.randint(1, 30), rng.randint(20, 120), rng.randint(60, 400)])
    chosen = []
    for trip in data["trips"]:
        late = [delays.get((trip["id"], day), 0) for day in near]
        if None not in late and max(late) + minutes <= 600 and _minutes(trip["first"]) >= minutes:
            chosen.append(trip["id"])
    needed = sum((trip, day) not in delays for trip in chosen for day in near)
    if not chosen or len(data["updates"]) + needed > MOST["updates"]:
        return None
    changed = copy.deepcopy(data)
    for trip in changed["trips"]:
        if trip["id"] in chosen:
            for name in ("first", "last"):
                trip[name] = _text(_minutes(trip[name]) - minutes)
            for day in near:
                late = max(0, delays.get((trip["id"], day), 0)) + minutes
                _set(changed["updates"], MOST["updates"], {"trip": trip["id"], "day": day}, "delay", late)
    return changed


def _compare_later(data, output, changed, changed_output):
    earlier = {old["id"]: _minutes(old["first"]) - _minutes(new["first"]) for old, new in zip(data["trips"], changed["trips"])}
    wanted = [row | {"planned": _text((_minutes(row["planned"]) - earlier[row["trip"]]) % DAY)} for row in output]
    mixed = {line for line in {trip["line"] for trip in data["trips"]}
             if len({earlier[trip["id"]] for trip in data["trips"] if trip["line"] == line}) > 1}
    full = _full(data, output)

    def key(row):
        return row["trip"], row["day"], row["planned"], row["expected"] or ""

    for line, cancelled, before, after in _by_line(data, wanted, changed_output):
        if line in mixed:
            if (cancelled or line not in full) and sorted(before, key=key) != sorted(after, key=key):
                return "trips planned earlier and as much later are not expected at the same times"
        elif before != after:
            return "a line planned earlier and as much later does not have the same departures"
    return None


# "split". Kind 3 ("Departures": a trip departs at `first` and then every `every` minutes; an update applies to all departures of its
# trip on a day). A trip becomes two: one ends before some departure and the other, with the same line, calendar and updates,
# starts there. The new id comes directly after the old one in the alphabet, so the board is the same but for that id.

def _split(data, rng):
    changed = copy.deepcopy(data)
    ids = {trip["id"] for trip in data["trips"]}
    done = False
    for trip in rng.sample(changed["trips"], len(changed["trips"])):
        first, last = _minutes(trip["first"]), _minutes(trip["last"])
        name = trip["id"] + "a"
        updates = [update for update in data["updates"] if update["trip"] == trip["id"]]
        # Not a trip longer than a day: two service days of it may be planned for the same moment.
        if (not trip["every"] <= last - first < DAY or len(name) > 8 or name in ids
                or len(changed["trips"]) >= MOST["trips"] or len(changed["updates"]) + len(updates) > MOST["updates"]):
            continue
        start = first + trip["every"] * rng.randint(1, (last - first) // trip["every"])
        changed["trips"].append(trip | {"id": name, "first": _text(start)})
        trip["last"] = _text(start - 1)
        changed["updates"] += [update | {"trip": name} for update in updates]
        done = True
    return changed if done else None


def _compare_split(data, output, changed, changed_output):
    ids = {trip["id"] for trip in data["trips"]}
    joined = [row if row["trip"] in ids else row | {"trip": row["trip"][:-1]} for row in changed_output]
    return None if joined == output else "trips split in two do not have the departures they had before"


COMPARE = {"same": _compare_same, "moved": _compare_moved, "per_line": _compare_per_line, "window": _compare_window,
           "cancelled": _compare_cancelled, "exception": _compare_exception, "later": _compare_later, "split": _compare_split}
