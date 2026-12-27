"""What must hold for every right answer. The kinds are those of the brief: 1 fact, 2 total, 3 effect of a change."""
import copy
import re
from datetime import date, timedelta

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
KEYS = {"line", "trip", "day", "planned", "expected"}
LISTS = ("calendars", "exceptions", "holidays", "trips", "updates")
DAY, LATEST = 1440, 1799
LOW, HIGH = date(2000, 1, 1), date(2099, 12, 31)


# ---- Facts about one output

def check(data, output):
    # Kind 1, "Output": a list of objects with exactly these keys and types.
    if type(output) is not list:
        return "not a list"
    for entry in output:
        if type(entry) is not dict or set(entry) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(entry["line"]) is not int or type(entry["trip"]) is not str or not _is_day(entry["day"]):
            return "a line, trip or day of the wrong form"
        # Kind 1, "Output": times of day from 00:00 to 23:59, expected may be null.
        if not _is_clock(entry["planned"]) or not (entry["expected"] is None or _is_clock(entry["expected"])):
            return "a time that is not on a clock"

    trips = {trip["id"]: trip for trip in data["trips"]}
    updated = {(update["trip"], update["day"]) for update in data["updates"]}
    # Kind 1, "Output": the trip and its line occur together in the input.
    if any(e["trip"] not in trips or trips[e["trip"]]["line"] != e["line"] for e in output):
        return "a trip with this line is not in the input"

    board = _board(data, output)
    _, end = _window(data)
    lateness, previous, regular = {}, {}, {}
    for d in board:
        trip, run = trips[d.trip], (d.trip, d.day)
        # Kind 1, "The board": bounds, later than now and at most `within` minutes after it.
        if d.moment > end:
            return f"{run} is outside the time the board looks ahead"
        # Kind 1, Input table: bound, a delay is at most 600 and early departures wait.
        if d.late is not None and d.late > 600:
            return f"{run} is expected before it is planned, or too late"
        # Kind 1, "Departures": without an update for the trip and day, a departure is neither late nor cancelled.
        if d.late != 0 and run not in updated:
            return f"{run} is late or cancelled, but has no update"
        # Kind 1, "Departures": an update applies to all departures of its trip on the service day.
        if lateness.setdefault(run, d.late) != d.late:
            return f"{run} has departures with different delays"
        # Kind 1, "Service days": bounds, the service time is between `first` and `last`.
        if not _minutes(trip["first"]) <= d.service <= _minutes(trip["last"]):
            return f"{run} departs outside its service times"
        # Kind 1, "Departures": `every` minutes between two departures of the trip.
        if run in previous and d.service - previous[run] != trip["every"]:
            return f"{run} has departures that are not `every` minutes apart"
        previous[run] = d.service
        # Kind 1, "The board": bound, at most `per_line` departures per line that are not cancelled.
        if d.late is not None:
            regular[d.line] = regular.get(d.line, 0) + 1
            if regular[d.line] > data["per_line"]:
                return f"line {d.line} has more than per_line departures"
    # Kind 1, "The board": order by planned time, line, trip id, service day, and no repeats.
    if any(a.key >= b.key for a, b in zip(board, board[1:])):
        return "the departures are not in the order of the board"
    return None


# ---- Changes

def changes(data, rng):
    return [("same board", _same_board(data, rng)), ("other board", _other_board(data, rng))]


def compare(name, data, output, changed, changed_output):
    if name == "same board":
        return _compare_same(data, output, changed, changed_output)
    return _compare_other(data, output, changed, changed_output)


def _same_board(data, rng):
    """Kind 3: every step below has no effect on the board, except that _weeks moves all days alike."""
    new = copy.deepcopy(data)
    today = date.fromisoformat(data["now"][:10])
    now = _minutes(data["now"][11:])
    # A service time is at most 29:59 and a delay at most 600, so no other service day reaches the board.
    days = [today + timedelta(offset) for offset in ((-1, 0, 1) if now + data["within"] >= DAY else (-1, 0))]
    for step in (_holidays, _weekdays, _periods, _last_times, _no_delays, _other_days, _idle_trip):
        if rng.random() < 0.8:
            step(new, days, rng)
    _weeks(new, rng)
    # Kind 3, "Input": all lists are in no particular order.
    for key in LISTS:
        rng.shuffle(new[key])
    return new


def _holidays(new, days, rng):
    """Kind 3, "Service days": a holiday counts as a Sunday, so it can be swapped for a weekday treated like Sunday."""
    special = [day for day in days if str(day) in new["holidays"]]
    for day in special:
        name = _weekday(day)
        if name != "sun":
            for calendar in new["calendars"]:
                _set_weekday(calendar, name, "sun" in calendar["weekdays"])
        new["holidays"].remove(str(day))
    sundays = [day for day in days if _weekday(day) == "sun"]
    if special or len(new["holidays"]) >= 50:
        return
    if sundays:
        new["holidays"].append(str(sundays[0]))
    elif rng.random() < 0.6:
        day = rng.choice(days)
        for calendar in new["calendars"]:
            _set_weekday(calendar, "sun", _weekday(day) in calendar["weekdays"])
        new["holidays"].append(str(day))


def _weekdays(new, days, rng):
    """Kind 3, "Service days": a weekday has no effect if its only day has an exception or is a holiday, or if no
    service day of the board falls on it."""
    excepted = {(e["calendar"], e["day"]) for e in new["exceptions"]}
    for calendar in new["calendars"]:
        needed = set()
        for day in days:
            if (calendar["id"], str(day)) not in excepted:
                needed.add("sun" if str(day) in new["holidays"] else _weekday(day))
        for name in WEEKDAYS:
            if name not in needed and rng.random() < 0.8:
                _set_weekday(calendar, name, name not in calendar["weekdays"])


def _periods(new, days, rng):
    """Kind 3, "Service days": both ends are included, and an exception decides before the period is looked at. So the
    period may end at the last day it is needed for, or go on over days with an exception."""
    excepted = {(e["calendar"], e["day"]) for e in new["exceptions"]}
    for calendar in new["calendars"]:
        start, end = date.fromisoformat(calendar["from"]), date.fromisoformat(calendar["to"])
        open_days = [day for day in days if (calendar["id"], str(day)) not in excepted]
        needed = [day for day in open_days if start <= day <= end]
        outside = [day for day in open_days if day not in needed]
        tight = needed and start == needed[0] and end == needed[-1]
        if needed and not outside and not tight and rng.random() < 0.6:
            calendar["from"], calendar["to"] = str(needed[0]), str(needed[-1])
        elif len(new["exceptions"]) + len(outside) <= 100:
            new["exceptions"] += [{"calendar": calendar["id"], "day": str(day), "runs": False} for day in outside]
            calendar["from"] = str(max(LOW, min(start, days[0]) - timedelta(rng.randint(1, 30))))
            calendar["to"] = str(min(HIGH, max(end, days[-1]) + timedelta(rng.randint(1, 30))))


def _last_times(new, days, rng):
    """Kind 3, "Departures": the final departure is the latest not after `last`, so `last` may move up to the next one."""
    for trip in new["trips"]:
        first, last = _minutes(trip["first"]), _minutes(trip["last"])
        spare = (last - first) % trip["every"]
        trip["last"] = _clock(last - spare if spare else min(LATEST, last + rng.randint(1, trip["every"] - 1)))


def _no_delays(new, days, rng):
    """Kind 3, "Departures": an early departure is expected at its planned time, as is one without an update."""
    kept = []
    for update in new["updates"]:
        if update["delay"] is not None and update["delay"] <= 0:
            if rng.random() < 0.5:
                continue
            update["delay"] = rng.randint(-60, 0)
        kept.append(update)
    new["updates"] = kept
    known = {(u["trip"], u["day"]) for u in kept}
    for trip in new["trips"]:
        day = str(rng.choice(days))
        if (trip["id"], day) not in known and len(kept) < 100 and rng.random() < 0.4:
            kept.append({"trip": trip["id"], "day": day, "delay": rng.randint(-60, 0)})


def _other_days(new, days, rng):
    """Kind 3, "Service days" and "Departures": an update or exception is for its own service day and calendar alone."""
    others = [str(days[0] - timedelta(1)), str(days[-1] + timedelta(1))]
    known = {(u["trip"], u["day"]) for u in new["updates"]}
    for trip in new["trips"]:
        day = rng.choice(others)
        if (trip["id"], day) not in known and len(new["updates"]) < 100 and rng.random() < 0.4:
            new["updates"].append({"trip": trip["id"], "day": day, "delay": rng.choice([None, rng.randint(1, 600)])})
    known = {(e["calendar"], e["day"]) for e in new["exceptions"]}
    for calendar in new["calendars"]:
        day = rng.choice(others)
        if (calendar["id"], day) not in known and len(new["exceptions"]) < 100 and rng.random() < 0.4:
            new["exceptions"].append({"calendar": calendar["id"], "day": day, "runs": rng.random() < 0.5})
    if len(new["calendars"]) < 20 and len(new["exceptions"]) + len(days) <= 100:
        name = _free(new["calendars"], rng)
        new["calendars"].append({"id": name, "weekdays": [], "from": str(days[0]), "to": str(days[-1])})
        new["exceptions"] += [{"calendar": name, "day": str(day), "runs": rng.random() < 0.5} for day in days]


def _idle_trip(new, days, rng):
    """Kind 3, "Service days": a trip has no departures while its calendar does not run."""
    if len(new["calendars"]) >= 20 or len(new["trips"]) >= 50 or len(new["exceptions"]) + len(days) > 100:
        return
    name = _free(new["calendars"], rng)
    calendar = {"id": name, "weekdays": list(WEEKDAYS), "from": str(days[0]), "to": str(days[-1])}
    reason = rng.choice(["weekdays", "ended", "starts", "exceptions"])
    if reason == "weekdays":
        calendar["weekdays"] = []
    elif reason == "ended":
        calendar["from"] = calendar["to"] = str(days[0] - timedelta(1))
    elif reason == "starts":
        calendar["from"] = calendar["to"] = str(days[-1] + timedelta(1))
    else:
        new["exceptions"] += [{"calendar": name, "day": str(day), "runs": False} for day in days]
    new["calendars"].append(calendar)
    line = rng.choice(new["trips"])["line"] if new["trips"] else 1
    new["trips"].append({"id": _free(new["trips"], rng), "line": line, "calendar": name,
                         "first": "00:00", "last": "29:59", "every": rng.randint(20, 60)})


def _weeks(new, rng):
    """Kind 3, "Service days" and "Input": weekdays repeat every 7 days and every day has 24 hours, so moving all days by
    whole weeks moves the board's days by as many."""
    days = [new["now"][:10], *new["holidays"]]
    days += [calendar[key] for calendar in new["calendars"] for key in ("from", "to")]
    days += [item["day"] for key in ("exceptions", "updates") for item in new[key]]
    low, high = date.fromisoformat(min(days)), date.fromisoformat(max(days))
    today = date.fromisoformat(new["now"][:10])
    back = min((low - LOW).days, (today - date(2001, 1, 1)).days) // 7
    ahead = min((HIGH - high).days, (date(2098, 12, 31) - today).days) // 7
    shift = timedelta(7 * rng.randint(-min(back, 60), min(ahead, 60)))

    def move(day):
        return str(date.fromisoformat(day) + shift)

    new["now"] = move(new["now"][:10]) + new["now"][10:]
    new["holidays"] = [move(day) for day in new["holidays"]]
    for calendar in new["calendars"]:
        calendar["from"], calendar["to"] = move(calendar["from"]), move(calendar["to"])
    for key in ("exceptions", "updates"):
        for item in new[key]:
            item["day"] = move(item["day"])


def _compare_same(data, output, changed, changed_output):
    # Kind 3: the same departures in the same order, with the service days moved like `now`.
    shift = date.fromisoformat(changed["now"][:10]) - date.fromisoformat(data["now"][:10])
    moved = [{**entry, "day": str(date.fromisoformat(entry["day"]) + shift)} for entry in output]
    return None if moved == changed_output else "a change without an effect changed the board"


def _other_board(data, rng):
    """Kind 3: the steps below have an effect that the spec states; _compare_other says which."""
    new = copy.deepcopy(data)
    today = date.fromisoformat(data["now"][:10])
    days = [str(today + timedelta(offset)) for offset in (-1, 0, 1)]
    _move_window(new, rng)
    # "The board": the board keeps the first `per_line` departures of a line.
    new["per_line"] = 20 if rng.random() < 0.8 else rng.randint(1, 20)
    if new["trips"] and rng.random() < 0.7:
        _change_delays(new, days, rng)
    if new["trips"] and rng.random() < 0.4:
        _stop_calendar(new, days, rng)
    if new["trips"] and rng.random() < 0.4:
        # "Departures": a trip departs at `first` and then again every `every` minutes.
        trip = rng.choice(new["trips"])
        first = _minutes(trip["first"]) + trip["every"]
        if first <= _minutes(trip["last"]):
            trip["first"] = _clock(first)
    return new


def _move_window(new, rng):
    """"The board": the departures later than `now` and at most `within` minutes after it."""
    now, end = _window(new)
    midnight = now - now % DAY
    starts = [now, now - rng.randint(1, 300), rng.randint(now, end - 1)]
    if end - midnight < DAY:
        starts += [midnight - rng.randint(1, min(60, DAY - (end - midnight)))] * 4
    if end > midnight + DAY:
        starts += [rng.randint(midnight + DAY, min(end - 1, midnight + DAY + 60))] * 4
    start = rng.choice(starts)
    start = max(start, end - DAY, date(2001, 1, 1).toordinal() * DAY)
    start = min(start, (date(2098, 12, 31).toordinal() + 1) * DAY - 1)
    longest = start + DAY - end
    end += rng.randint(0, min(longest, 120))
    new["now"] = f"{date.fromordinal(start // DAY)} {_clock(start % DAY)}"
    new["within"] = end - start


def _change_delays(new, days, rng):
    """"Departures": an update applies to all departures of its trip on the service day `day`, and to no others."""
    near = [update for update in new["updates"] if update["day"] in days]
    for update in near:
        if rng.random() < 0.4:
            update["delay"] = None if rng.random() < 0.3 else rng.randint(0, 90)
    trip, day = rng.choice(new["trips"])["id"], rng.choice(days)
    if len(new["updates"]) < 100 and not any(u["trip"] == trip and u["day"] == day for u in near):
        new["updates"].append({"trip": trip, "day": day, "delay": None if rng.random() < 0.3 else rng.randint(1, 90)})


def _stop_calendar(new, days, rng):
    """"Service days": an exception decides for its calendar and day alone."""
    calendar, day = rng.choice(new["trips"])["calendar"], rng.choice(days)
    for exception in new["exceptions"]:
        if exception["calendar"] == calendar and exception["day"] == day:
            exception["runs"] = False
            return
    if len(new["exceptions"]) < 100:
        new["exceptions"].append({"calendar": calendar, "day": day, "runs": False})


def _compare_other(data, output, changed, changed_output):
    old, new = _board(data, output), _board(changed, changed_output)
    calendars = {trip["id"]: trip["calendar"] for trip in data["trips"]}
    firsts = {trip["id"]: _minutes(trip["first"]) for trip in changed["trips"]}
    stopped = _stopped(changed) - _stopped(data)
    before, after = _delays(data), _delays(changed)
    moved = {run for run in before.keys() | after.keys() if before.get(run, 0) != after.get(run, 0)}

    # Kind 3, "Service days": a calendar with a new exception does not run on that day.
    if any((calendars[d.trip], d.day) in stopped for d in new):
        return "a departure on a day on which an exception stops its calendar"
    left = [d for d in old if (calendars[d.trip], d.day) not in stopped and d.service >= firsts[d.trip]]

    # Kind 3, "Departures": a changed update changes the delay of its trip and day, all other delays stay.
    shown = {d.key: d for d in new}
    for d in left:
        late = after.get((d.trip, d.day), 0) if (d.trip, d.day) in moved else d.late
        if d.key in shown and shown[d.key].late != late:
            return f"{d.trip} of {d.day}: the change of its delay is not the change of its update"
    # Kind 3, "The board": a departure that is in the time of both boards is on both, unless its line is full there.
    return (_missing(left, new, after, moved, changed) or _missing(new, old, before, moved, data))


def _missing(departures, board, delays, moved, data):
    """A departure that should be on `board`, the board of `data`, too, and isn't."""
    now, end = _window(data)
    keys, lines = {d.key for d in board}, {}
    for d in board:
        if d.late is not None:
            lines.setdefault(d.line, []).append(d.key)
    for d in departures:
        late = delays.get((d.trip, d.day), 0) if (d.trip, d.day) in moved else d.late
        if d.key in keys or not now < d.planned + (late or 0) <= end:
            continue
        line = lines.get(d.line, [])
        if late is None or len(line) < data["per_line"] or d.key < max(line):
            return f"{d.trip} of {d.day} is on one board and missing on the other"
    return None


# ---- Reading inputs and outputs

class _Departure:
    """An entry of the output with its times as minutes on one time line, read from the clock times nearest after now."""

    def __init__(self, entry, now):
        self.line, self.trip, self.day = entry["line"], entry["trip"], entry["day"]
        planned = _minutes(entry["planned"])
        actual = planned if entry["expected"] is None else _minutes(entry["expected"])
        self.moment = now + 1 + (actual - now - 1) % DAY
        self.late = None if entry["expected"] is None else (actual - planned) % DAY
        self.planned = self.moment - (self.late or 0)
        self.service = self.planned - date.fromisoformat(self.day).toordinal() * DAY
        self.key = (self.planned, self.line, self.trip, self.day)


def _board(data, output):
    now, _ = _window(data)
    return [_Departure(entry, now) for entry in output]


def _window(data):
    now = date.fromisoformat(data["now"][:10]).toordinal() * DAY + _minutes(data["now"][11:])
    return now, now + data["within"]


def _delays(data):
    return {(u["trip"], u["day"]): None if u["delay"] is None else max(0, u["delay"]) for u in data["updates"]}


def _stopped(data):
    return {(e["calendar"], e["day"]) for e in data["exceptions"] if not e["runs"]}


def _set_weekday(calendar, name, wanted):
    calendar["weekdays"] = [day for day in calendar["weekdays"] if day != name] + [name] * wanted


def _free(items, rng):
    taken = {item["id"] for item in items}
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 8)))
        if name not in taken:
            return name


def _weekday(day):
    return WEEKDAYS[day.weekday()]


def _minutes(clock):
    return int(clock[:2]) * 60 + int(clock[3:])


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _is_clock(text):
    return type(text) is str and re.fullmatch("([01][0-9]|2[0-3]):[0-5][0-9]", text) is not None


def _is_day(text):
    if type(text) is not str or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
