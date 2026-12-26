"""Properties of bus_timetable. Each comment gives the kind from the brief and the rule of the spec."""
import copy
import re
from datetime import date, timedelta
from typing import NamedTuple

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY = 1440
LAST_MINUTE = 1799
NEAR = (-1, 0, 1)  # service times end at 29:59 and delays at 600 minutes, so no other service day reaches the board
KEYS = {"line", "trip", "day", "planned", "expected"}
CLOCK = re.compile("([01][0-9]|2[0-3]):[0-5][0-9]")


class Departure(NamedTuple):
    """Moments are in minutes, counted from one fixed day for all inputs."""
    planned: int
    line: int
    trip: str
    day: int
    expected: int | None


# --- one output ---

def check(data, output):
    # Kind 1. Output: a list of objects with exactly the keys shown, integers, days and times of day; trips from the input.
    if type(output) is not list:
        return "not a list"
    trips = {trip["id"]: trip for trip in data["trips"]}
    for entry in output:
        if type(entry) is not dict or set(entry) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(entry["trip"]) is not str or entry["trip"] not in trips:
            return "an entry has an unknown trip"
        if type(entry["line"]) is not int or entry["line"] != trips[entry["trip"]]["line"]:
            return "an entry does not have the line number of its trip"
        if not _is_day(entry["day"]):
            return "day is not a day"
        if not _is_clock(entry["planned"]) or not (entry["expected"] is None or _is_clock(entry["expected"])):
            return "planned or expected is not a time of day"

    now, end = _window(data)
    board = _departures(data, output)
    delays = {}
    for update in data["updates"]:
        delays.setdefault(update["trip"], set()).add(update["delay"])
    late, seen = {}, {}
    for departure in board:
        trip = trips[departure.trip]
        # Kind 1, bounds. The board: later than now and at most `within` minutes after now.
        if not now < _moment(departure) <= end:
            return f"{departure.trip} is outside the time of the board"
        # Kind 1, bounds. Departures: none before `first` or after `last` of the service day.
        service = departure.planned - departure.day * DAY
        if not _minutes(trip["first"]) <= service <= _minutes(trip["last"]):
            return f"{departure.trip} departs outside its service times"
        # Kind 1, values that occur in the input. Updates: a delay or a cancellation comes from an update of the trip.
        delay = None if departure.expected is None else departure.expected - departure.planned
        if delay != 0 and delay not in delays.get(departure.trip, ()):
            return f"{departure.trip} has a delay that none of its updates has"
        # Kind 1, inside the output. Updates: an update applies to all departures of its trip on the service day.
        if late.setdefault((departure.trip, departure.day), delay) != delay:
            return f"{departure.trip} has two delays on one service day"
        # Kind 1, inside the output. Departures: two of a trip and service day are a multiple of `every` apart.
        if (departure.planned - seen.setdefault((departure.trip, departure.day), departure.planned)) % trip["every"]:
            return f"{departure.trip} does not depart every {trip['every']} minutes"

    # Kind 1, order and no repeats. The board: by planned time, line number, trip id, service day.
    for one, other in zip(board, board[1:]):
        if not one[:4] < other[:4]:
            return f"{one.trip} and {other.trip} are in the wrong order or the same"
    # Kind 1, bound. The board: at most `per_line` departures of a line that are not cancelled.
    for line in {departure.line for departure in board}:
        if sum(d.line == line and d.expected is not None for d in board) > data["per_line"]:
            return f"too many departures of line {line}"
    return None


# --- changed inputs ---

def changes(data, rng):
    return [("same board", _rewritten(data, rng)), ("other window", _other_window(data, rng)),
            ("other trips", _other_trips(data, rng))]


def compare(name, data, output, changed, changed_output):
    if name == "same board":
        # Kind 3. The changes in _rewritten have no effect, except that all days move by the same number of weeks.
        moved = _today(changed) - _today(data)
        if [{**entry, "day": str(date.fromisoformat(entry["day"]) + moved)} for entry in output] != changed_output:
            return "the board is not the same after a change without effect"
        return None

    board, other = _departures(data, output), _departures(changed, changed_output)
    # Kind 3. Service days: an exception that says the calendar does not run takes away its departures of that day.
    calendars = {trip["id"]: trip["calendar"] for trip in data["trips"]}
    stopped = _stopped(changed)
    if any((calendars[d.trip], d.day) in stopped for d in other):
        return "a departure of a day on which its calendar does not run"
    # Kind 3. A departure on one board is also on the other, moved as its trip and update were, if it is in the time of
    # that board and not cut off there. The board: of each line the first `per_line` that are not cancelled are kept,
    # and all cancelled ones.
    for departures, source, target, there in ((board, data, changed, other), (other, changed, data, board)):
        missing = _missing(_carried(departures, source, target), there, target["per_line"])
        if missing:
            return f"a departure of {missing.trip} is on one board and not on the other"
    return None


def _rewritten(data, rng):
    """Kind 3: changes that have no effect."""
    new = copy.deepcopy(data)
    today = _today(data)
    near = [today + timedelta(offset) for offset in NEAR]

    # Service days: a holiday counts as a Sunday. So a day may stop being one if its weekday is then treated as Sunday
    # was, and become one if Sunday is then treated as its weekday was.
    old_names = [_weekday(data, day) for day in near]
    names, holidays = list(old_names), set(data["holidays"])
    for i in rng.sample(range(3), 3):
        text, weekday = str(near[i]), WEEKDAYS[near[i].weekday()]
        if text in holidays:
            if rng.random() < 0.8:
                holidays.remove(text)
                names[i] = weekday
        elif "sun" not in names and "sun" not in old_names and len(holidays) < 50 and rng.random() < 0.5:
            holidays.add(text)
            names[i] = "sun"

    # Service days: an exception decides alone, so weekdays and period don't matter on its day. Weekdays and periods
    # don't matter either for days that can't reach the board.
    excepted = {(e["calendar"], e["day"]) for e in data["exceptions"]}
    for calendar in new["calendars"]:
        free = [i for i in range(3) if (calendar["id"], str(near[i])) not in excepted]
        kept = {names[i]: old_names[i] in calendar["weekdays"] for i in free}
        calendar["weekdays"] = [day for day in WEEKDAYS if kept.get(day, day not in calendar["weekdays"])]
        calendar["from"], calendar["to"] = _period(calendar, near, free, rng)

    # Updates: an early departure is expected at its planned time, as is one without an update.
    updates = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    for trip in data["trips"]:
        for day in near:
            key = trip["id"], str(day)
            if key in updates:
                if updates[key] is not None and updates[key] <= 0:
                    del updates[key]
                    if rng.random() < 0.6:
                        updates[key] = rng.randint(-60, 0)
            elif len(updates) < 100 and rng.random() < 0.2:
                updates[key] = rng.randint(-60, 0)

    # Updates and exceptions are for their day alone, and these days can't reach the board.
    far = [str(today + timedelta(offset)) for offset in (-7, -3, -2, 2, 3, 7)]
    far = [day for day in far if "2000" <= day[:4] <= "2099"]
    exceptions = {(e["calendar"], e["day"]): e["runs"] for e in data["exceptions"]}
    for _ in range(2):
        if data["trips"] and len(updates) < 100:
            updates.setdefault((rng.choice(data["trips"])["id"], rng.choice(far)), rng.choice([None, 30]))
        if data["calendars"] and len(exceptions) < 100:
            exceptions.setdefault((rng.choice(data["calendars"])["id"], rng.choice(far)), rng.random() < 0.5)
    new["holidays"] = sorted(holidays)
    new["updates"] = [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()]
    new["exceptions"] = [{"calendar": name, "day": day, "runs": runs} for (name, day), runs in exceptions.items()]

    # Departures: the final one is the latest that is not after `last`, so `last` may be anywhere from there to just
    # before the next.
    for trip in new["trips"]:
        first, last = _minutes(trip["first"]), _minutes(trip["last"])
        final = last - (last - first) % trip["every"]
        most = min(final + trip["every"] - 1, LAST_MINUTE)
        trip["last"] = _clock(rng.randint(final + 1, most) if last == final < most else final)

    # Input: all lists are in no particular order.
    for name in ("calendars", "exceptions", "holidays", "trips", "updates"):
        rng.shuffle(new[name])
    for calendar in new["calendars"]:
        rng.shuffle(calendar["weekdays"])

    # Service days: weekdays repeat every seven days, so all days may move by whole weeks.
    return _moved(new, timedelta(7 * rng.randint(-60, 60))) or new


def _period(calendar, near, free, rng):
    """Another period that treats the days without an exception as before, and the others differently if it can."""
    old = [calendar["from"] <= str(day) <= calendar["to"] for day in near]
    choices = []
    for start in range(-2, 3):
        for end in range(start, 3):
            new = [start <= offset <= end for offset in NEAR]
            if all(new[i] == old[i] for i in free):
                choices.append((sum(a != b for a, b in zip(new, old)), start, end))
    most = max(choice[0] for choice in choices)
    _, start, end = rng.choice([choice for choice in choices if choice[0] == most])
    return str(near[1] + timedelta(start)), str(near[1] + timedelta(end))


def _moved(data, by):
    """`data` with all days moved, or None if one would leave the years allowed."""
    new = copy.deepcopy(data)

    def move(text):
        return str(date.fromisoformat(text) + by)

    try:
        new["now"] = move(data["now"][:10]) + data["now"][10:]
        new["holidays"] = [move(day) for day in data["holidays"]]
        for item in new["exceptions"] + new["updates"]:
            item["day"] = move(item["day"])
        for calendar in new["calendars"]:
            calendar["from"], calendar["to"] = move(calendar["from"]), move(calendar["to"])
    except OverflowError:
        return None
    days = new["holidays"] + [item["day"] for item in new["exceptions"] + new["updates"]]
    days += [day for calendar in new["calendars"] for day in (calendar["from"], calendar["to"])]
    allowed = all("2000" <= day[:4] <= "2099" for day in days) and "2001" <= new["now"][:4] <= "2098"
    return new if allowed else None


def _other_window(data, rng):
    """Kind 3. The board: only `now`, `within` and `per_line` change, so both boards show the same departures where their
    times overlap, up to the cut per line."""
    new = copy.deepcopy(data)
    now, end = _window(data)
    midnight = now - now % DAY
    if end > midnight + DAY and rng.random() < 0.6:
        start = rng.randint(midnight + DAY, min(end - 1, midnight + DAY + 60))
    else:
        start = rng.randint(midnight - 120, midnight - 1) if rng.random() < 0.7 else now - rng.randint(1, 120)
        if end - start > DAY:
            start = max(end - DAY, now - 120)
    if not "2001" <= str(date.fromordinal(start // DAY))[:4] <= "2098":
        start = now
    stop = min(end + rng.choice([1, rng.randint(1, 60)]), start + DAY)
    new["now"] = f"{date.fromordinal(start // DAY)} {_clock(start % DAY)}"
    new["within"] = stop - start
    new["per_line"] = 20 if data["per_line"] < 20 else rng.randint(1, 19)
    return new


def _other_trips(data, rng):
    """Kind 3: each trip gets another update, other service times, or stays; one calendar may stop for a day."""
    new = copy.deepcopy(data)
    today = _today(data)
    updates = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    for trip in new["trips"]:
        first, last, every = _minutes(trip["first"]), _minutes(trip["last"]), trip["every"]
        kind = rng.random()
        if kind < 0.45:
            # Updates: a delayed departure is expected that many minutes after its planned time, an early one at its
            # planned time, and a cancelled one has no expected time.
            for offset in rng.sample(NEAR, 2):
                key = trip["id"], str(today + timedelta(offset))
                if key in updates or len(updates) < 100:
                    updates[key] = rng.choice([None, rng.randint(1, 60), rng.randint(-60, 0)])
        elif kind < 0.65:
            # Departures: they start at `first` and go on from there, so they move with `first` and `last`.
            by = min(max(rng.randint(-30, 30), -first), LAST_MINUTE - last)
            trip["first"], trip["last"] = _clock(first + by), _clock(last + by)
        elif kind < 0.8:
            # Departures: one interval more at the start or the end adds departures there and changes no other.
            if first >= every:
                trip["first"] = _clock(first - every)
            elif last + every <= LAST_MINUTE:
                trip["last"] = _clock(last + every)
    new["updates"] = [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()]
    if data["calendars"] and rng.random() < 0.4:
        # Service days: an exception decides for its calendar and day alone.
        key = rng.choice(data["calendars"])["id"], str(today + timedelta(rng.choice(NEAR)))
        exceptions = {(e["calendar"], e["day"]): e["runs"] for e in data["exceptions"]}
        if key in exceptions or len(exceptions) < 100:
            exceptions[key] = False
            new["exceptions"] = [{"calendar": name, "day": day, "runs": runs}
                                 for (name, day), runs in exceptions.items()]
    return new


# --- comparing two boards ---

def _carried(departures, source, target):
    """The departures of one board as the change moves them, without those that the change takes off the other board."""
    before, after = ({trip["id"]: trip for trip in data["trips"]} for data in (source, target))
    old, new = ({(u["trip"], u["day"]): u["delay"] for u in data["updates"]} for data in (source, target))
    stopped = _stopped(target)
    now, end = _window(target)
    for departure in departures:
        one, other = before[departure.trip], after[departure.trip]
        if (other["calendar"], departure.day) in stopped:
            continue
        by = _minutes(other["first"]) - _minutes(one["first"])
        moved = by == _minutes(other["last"]) - _minutes(one["last"])
        planned = departure.planned + (by if moved else 0)
        if not _minutes(other["first"]) <= planned - departure.day * DAY <= _minutes(other["last"]):
            continue
        key = departure.trip, str(date.fromordinal(departure.day))
        if old.get(key, 0) != new.get(key, 0):
            delay = new.get(key, 0)
            expected = None if delay is None else planned + max(delay, 0)
        else:
            expected = None if departure.expected is None else departure.expected - departure.planned + planned
        result = departure._replace(planned=planned, expected=expected)
        if now < _moment(result) <= end:
            yield result


def _missing(wanted, board, per_line):
    """A departure that is not on the board although the cut per line can't have taken it, or None."""
    shown = {}
    for departure in board:
        if departure.expected is not None:
            shown.setdefault(departure.line, []).append(departure[:4])
    there = set(board)
    for departure in wanted:
        if departure not in there:
            line = shown.get(departure.line, [])
            if departure.expected is None or len(line) < per_line or departure[:4] < max(line):
                return departure
    return None


def _stopped(data):
    return {(e["calendar"], date.fromisoformat(e["day"]).toordinal()) for e in data["exceptions"] if not e["runs"]}


def _departures(data, output):
    """The entries with full moments. The board covers at most 24 hours, so a time of day on it is one moment."""
    now, _ = _window(data)
    result = []
    for entry in output:
        shown = entry["planned"] if entry["expected"] is None else entry["expected"]
        moment = now + 1 + (_minutes(shown) - now - 1) % DAY
        planned = moment - (_minutes(shown) - _minutes(entry["planned"])) % DAY
        expected = None if entry["expected"] is None else moment
        day = date.fromisoformat(entry["day"]).toordinal()
        result.append(Departure(planned, entry["line"], entry["trip"], day, expected))
    return result


def _moment(departure):
    return departure.planned if departure.expected is None else departure.expected


def _window(data):
    now = _today(data).toordinal() * DAY + _minutes(data["now"][11:])
    return now, now + data["within"]


def _today(data):
    return date.fromisoformat(data["now"][:10])


def _weekday(data, day):
    return "sun" if str(day) in data["holidays"] else WEEKDAYS[day.weekday()]


def _minutes(clock):
    return int(clock[:2]) * 60 + int(clock[3:])


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _is_clock(text):
    return type(text) is str and CLOCK.fullmatch(text) is not None


def _is_day(text):
    if type(text) is not str or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
