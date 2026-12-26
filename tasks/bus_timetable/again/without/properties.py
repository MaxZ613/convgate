"""Properties of a right answer. Each comment gives the kind (1, 2 or 3, see BRIEF.md) and the rule of spec.md."""
import copy
import random
import re
from collections import Counter
from datetime import date

DAY = 1440
LATEST = 1799  # 29:59
MOST = {"calendars": 20, "exceptions": 100, "holidays": 50, "trips": 50, "updates": 100}
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
KEYS = {"line", "trip", "day", "planned", "expected"}


# ---- Reading times ----

def _minutes(text):
    return int(text[:2]) * 60 + int(text[3:])


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _number(day):
    return date.fromisoformat(day).toordinal()


def _text(number):
    return str(date.fromordinal(number))


def _now(data):
    return _number(data["now"][:10]) * DAY + _minutes(data["now"][11:])


def _now_text(moment):
    return f"{_text(moment // DAY)} {_clock(moment % DAY)}"


def _row(now, entry):
    """(planned moment, line, trip, day, expected moment or None), from the clock times shown and now."""
    shown = entry["planned"] if entry["expected"] is None else entry["expected"]
    moment = now + ((_minutes(shown) - now - 1) % DAY) + 1
    if entry["expected"] is None:
        return moment, entry["line"], entry["trip"], entry["day"], None
    late = (_minutes(entry["expected"]) - _minutes(entry["planned"])) % DAY
    return moment - late, entry["line"], entry["trip"], entry["day"], moment


def _rows(data, output):
    now = _now(data)
    return [_row(now, entry) for entry in output]


# ---- One output ----

def check(data, output):
    # Kind 1, shape. "Objects have exactly the keys shown. Numbers are integers"; times "from 00:00 to 23:59".
    if type(output) is not list:
        return "the output is not a list"
    for entry in output:
        if type(entry) is not dict or set(entry) != KEYS:
            return "an entry does not have exactly the five keys"
        if type(entry["line"]) is not int or type(entry["trip"]) is not str:
            return "line is not an integer or trip is not a string"
        if not _is_day(entry["day"]):
            return "day is not a day"
        if not _is_clock(entry["planned"]) or not (entry["expected"] is None or _is_clock(entry["expected"])):
            return "a time is not from 00:00 to 23:59"

    # Kind 1, names that occur in the input. An entry is a departure of a trip, which has a line.
    if not {(e["line"], e["trip"]) for e in output} <= {(t["line"], t["id"]) for t in data["trips"]}:
        return "no trip has this id and line"

    # Kind 1, names that occur in the input. Only an update cancels a trip or makes it late.
    cancelled = {u["trip"] for u in data["updates"] if u["delay"] is None}
    late = {u["trip"] for u in data["updates"] if u["delay"] is not None and u["delay"] > 0}
    for entry in output:
        if entry["expected"] is None and entry["trip"] not in cancelled:
            return "a departure is cancelled, but no update cancels its trip"
        if entry["expected"] not in (None, entry["planned"]) and entry["trip"] not in late:
            return "a departure is late, but no update makes its trip late"

    rows, now = _rows(data, output), _now(data)
    trips = {trip["id"]: trip for trip in data["trips"]}
    for planned, _, trip, day, expected in rows:
        # Kind 1, bounds. "later than now and at most within minutes after now"; a cancelled one by its planned time.
        if (planned if expected is None else expected) > now + data["within"]:
            return "a departure is not later than now and at most `within` minutes after it"
        # Kind 1, bounds. An early departure is expected at its planned time, and a delay is at most 600.
        if expected is not None and expected - planned > 600:
            return "a departure is expected before its planned time, or more than 600 minutes after it"
        # Kind 1, bounds. Departures lie between `first` and `last`, counted from the start of the service day.
        service = planned - _number(day) * DAY
        if not _minutes(trips[trip]["first"]) <= service <= _minutes(trips[trip]["last"]):
            return "a departure is not between the first and last time of its trip on its service day"

    # Kind 1, no repeats and order. "in order of planned time", then line, trip id and service day.
    keys = [row[:4] for row in rows]
    if len(set(keys)) < len(keys):
        return "a departure is on the board twice"
    if keys != sorted(keys):
        return "the board is not in order of planned time, line, trip and service day"

    # Kind 1, length. The board keeps `per_line` departures of a line that are not cancelled.
    if any(n > data["per_line"] for n in Counter(row[1] for row in rows if row[4] is not None).values()):
        return "a line has more than per_line departures that are not cancelled"

    seen = {}
    for planned, _, trip, day, expected in rows:
        wait = None if expected is None else expected - planned
        before, same = seen.setdefault((trip, day), (planned, wait))
        # Kind 1, the output alone. "An update applies to all departures of its trip on the service day".
        if wait != same:
            return "departures of one trip and service day are not equally late or cancelled"
        # Kind 1, the output against the input. "departs at first and then again every `every` minutes".
        if (planned - before) % trips[trip]["every"]:
            return "departures of one trip and service day are not a multiple of `every` apart"
    return None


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


# ---- Changed inputs ----

def changes(data, rng):
    seed = rng.randrange(10**9)
    found = [
        ("same board", _same_board(data, rng)),
        (f"trips added {seed}", _with_added(data, seed)[0]),
        ("other window and per_line", _other_window(data, rng)),
        ("other updates", _other_updates(data, rng)),
    ]
    return [(name, changed) for name, changed in found if changed is not None]


def compare(name, data, output, changed, changed_output):
    if name == "same board":
        return _compare_same_board(data, output, changed, changed_output)
    if name.startswith("trips added"):
        return _compare_added(int(name.split()[-1]), data, output, changed_output)
    if name == "other window and per_line":
        return _compare_departures(data, output, changed, changed_output, {})
    return _compare_updates(data, output, changed, changed_output)


# ---- Same board ----
# Kind 3: a shift, a new order, and items added or changed that must have no effect. The board stays as it is, apart from
# the shift and the new line numbers.

def _same_board(data, rng):
    new = copy.deepcopy(data)
    today = _number(data["now"][:10])
    _shift_times(new, rng)
    _renumber_lines(new, rng)
    _early_updates(new, today, rng)
    _far_days(new, today, rng)
    _sunday_holidays(new, today, rng)
    _shift_weeks(new, rng)
    # "All lists are in no particular order".
    for name in MOST:
        rng.shuffle(new[name])
    for calendar in new["calendars"]:
        rng.shuffle(calendar["weekdays"])
    return new


def _shift_times(new, rng):
    # "Service times count from the start of that day and go on past midnight": now, first and last move together.
    # "Its final departure is the latest one that is not after last": last may lie anywhere before the next one.
    spans = []
    for trip in new["trips"]:
        first, last = _minutes(trip["first"]), _minutes(trip["last"])
        spans.append((trip, first, last - (last - first) % trip["every"]))
    low = max([-DAY, *(-first for _, first, _ in spans)])
    high = min([DAY, *(LATEST - last for _, _, last in spans)])
    now = _now(new)
    midnight = [m for m in range(low, high + 1) if m and min((now + m) % DAY, -(now + m) % DAY) <= 30]
    move = rng.choice(midnight) if midnight and rng.random() < 0.7 else rng.randint(low, high)
    if not "2001" <= _now_text(now + move)[:4] <= "2098":
        move = 0
    new["now"] = _now_text(now + move)
    for trip, first, last in spans:
        spare = min(trip["every"] - 1, LATEST - last - move)
        trip["first"] = _clock(first + move)
        trip["last"] = _clock(last + move + rng.choice([0, spare, rng.randint(0, spare)]))


def _renumber_lines(new, rng):
    # "ordered by line number, lowest first": only the order of the line numbers matters.
    old = sorted({trip["line"] for trip in new["trips"]})
    pool = {*rng.sample(range(1, 10), 5), *rng.sample(range(10, 100), 10), *rng.sample(range(100, 1000), 50)}
    lines = dict(zip(old, sorted(rng.sample(sorted(pool), len(old)))))
    for trip in new["trips"]:
        trip["line"] = lines[trip["line"]]


def _early_updates(new, today, rng):
    # "an early departure is expected at its planned time, as is one without an update".
    kept = [u for u in new["updates"] if u["delay"] is None or u["delay"] > 0 or rng.random() < 0.5]
    for update in kept:
        if update["delay"] is not None and update["delay"] <= 0:
            update["delay"] = rng.randint(-60, 0)
    taken = {(u["trip"], u["day"]) for u in kept}
    for trip in new["trips"]:
        day = _text(today + rng.choice([-1, 0, 0, 1]))
        if len(kept) < 95 and (trip["id"], day) not in taken and rng.random() < 0.4:
            kept.append({"trip": trip["id"], "day": day, "delay": rng.randint(-60, 0)})
    new["updates"] = kept


def _far_days(new, today, rng):
    # Updates, exceptions and holidays are for their day alone. Service times end at 29:59, a delay is at most 600 and
    # `within` at most 1440, so no departure of a service day two or more days from today can be on the board.
    days = [_text(today + shift) for shift in (-7, -2, 2, 7)]
    updated = {(u["trip"], u["day"]) for u in new["updates"]}
    for trip in rng.sample(new["trips"], min(3, len(new["trips"]))):
        day = rng.choice(days)
        if len(new["updates"]) < 100 and (trip["id"], day) not in updated:
            new["updates"].append({"trip": trip["id"], "day": day, "delay": rng.choice([None, rng.randint(1, 60)])})
    excepted = {(e["calendar"], e["day"]) for e in new["exceptions"]}
    for calendar in rng.sample(new["calendars"], min(3, len(new["calendars"]))):
        day = rng.choice(days)
        if len(new["exceptions"]) < 100 and (calendar["id"], day) not in excepted:
            new["exceptions"].append({"calendar": calendar["id"], "day": day, "runs": rng.random() < 0.5})
    day = rng.choice(days)
    if len(new["holidays"]) < 50 and day not in new["holidays"]:
        new["holidays"].append(day)


def _sunday_holidays(new, today, rng):
    # "A holiday counts as a Sunday": on a Sunday it changes nothing.
    for number in (today - 1, today, today + 1):
        day = _text(number)
        if date.fromordinal(number).weekday() == 6:
            if day in new["holidays"]:
                new["holidays"].remove(day)
            elif len(new["holidays"]) < 50:
                new["holidays"].append(day)


def _shift_weeks(new, rng):
    # "every day has 24 hours", and weekdays repeat every seven days: all days move by the same number of weeks.
    days = [new["now"][:10], *new["holidays"], *(e["day"] for e in new["exceptions"]), *(u["day"] for u in new["updates"])]
    days += [c[end] for c in new["calendars"] for end in ("from", "to")]
    now = _number(new["now"][:10])
    low = max(_number("2000-01-01") - _number(min(days)), _number("2001-01-01") - now)
    high = min(_number("2099-12-31") - _number(max(days)), _number("2098-12-31") - now)
    move = 7 * rng.randint(max(-(-low // 7), -600), min(high // 7, 600))
    new["now"] = _text(now + move) + new["now"][10:]
    new["holidays"] = [_text(_number(day) + move) for day in new["holidays"]]
    for item in new["exceptions"] + new["updates"]:
        item["day"] = _text(_number(item["day"]) + move)
    for calendar in new["calendars"]:
        for end in ("from", "to"):
            calendar[end] = _text(_number(calendar[end]) + move)


def _compare_same_board(data, output, changed, changed_output):
    lines = {trip["id"]: trip["line"] for trip in changed["trips"]}
    weeks = 0
    if data["trips"]:
        # The trips give the shift of the clock, and now gives the rest.
        trip = data["trips"][0]
        first = next(t["first"] for t in changed["trips"] if t["id"] == trip["id"])
        weeks = _now(changed) - _now(data) - (_minutes(first) - _minutes(trip["first"]))
    move = _now(changed) - _now(data)
    wanted = [(planned + move, lines[trip], trip, _text(_number(day) + weeks // DAY), None if expected is None else expected + move)
              for planned, _, trip, day, expected in _rows(data, output)]
    if wanted != _rows(changed, changed_output):
        return "a shift, a new order or items without effect changed the board"
    return None


# ---- Trips added ----
# Kind 3: items added whose whole effect the spec states directly. Every added trip has a calendar of its own and a line that
# was not there, so the departures that were on the board stay, and only those named with each addition join them.

class _Added:
    def __init__(self, data, seed):
        self.data, self.rng = copy.deepcopy(data), random.Random(seed)
        self.now, self.within, self.per_line = _now(data), data["within"], data["per_line"]
        self.end = self.now + self.within
        self.effect = []  # (planned, line, trip, day, expected) of each departure that joins the board
        self.lines = {trip["line"] for trip in data["trips"]}
        self.names = {item["id"] for item in data["trips"] + data["calendars"]}

    def name(self):
        while True:
            name = "".join(self.rng.choice("abcxyz") for _ in range(self.rng.randint(1, 4)))
            if name not in self.names:
                self.names.add(name)
                return name

    def line(self):
        while True:
            line = self.rng.randint(1, self.rng.choice([30, 99, 999]))
            if line not in self.lines:
                self.lines.add(line)
                return line

    def room(self, trips):
        """Whether that many trips fit, each with a calendar, an exception and two updates."""
        need = {"calendars": trips, "exceptions": trips, "holidays": 0, "trips": trips, "updates": 2 * trips}
        return all(len(self.data[name]) + n <= MOST[name] for name, n in need.items())

    def day_of(self, first, last):
        """A service day on which both moments are service times, or None."""
        day = first // DAY
        days = [d for d in (day, day - 1) if last - d * DAY <= LATEST]
        return self.rng.choice(days) if days else None

    def weekday(self, day):
        return "sun" if _text(day) in self.data["holidays"] else WEEKDAYS[date.fromordinal(day).weekday()]

    def calendar(self, start, end, weekdays, day=None, runs=None):
        name = self.name()
        self.data["calendars"].append(
            {"id": name, "weekdays": self.rng.sample(weekdays, len(weekdays)), "from": _text(start), "to": _text(end)})
        if day is not None:
            self.data["exceptions"].append({"calendar": name, "day": _text(day), "runs": runs})
        return name

    def trip(self, calendar, line, day, first, last, every, delay=0):
        name = self.name()
        self.data["trips"].append({"id": name, "line": line, "calendar": calendar, "first": _clock(first - day * DAY),
                                   "last": _clock(last - day * DAY), "every": every})
        if delay != 0:
            self.data["updates"].append({"trip": name, "day": _text(day), "delay": delay})
        return name

    def joins(self, planned, line, trip, day, expected):
        self.effect.append((planned, line, trip, _text(day), expected))


def _with_added(data, seed):
    added = _Added(data, seed)
    rng = added.rng
    _add_holidays(added)
    late = rng.choice([rng.randint(1, 30), rng.randint(1, 600)])
    _add_at_ends(added, 0, rng.choice([0, rng.randint(-60, -1)]))
    _add_at_ends(added, 1, rng.choice([0, rng.randint(-60, -1)]))
    _add_at_ends(added, rng.randint(0, 1), late)
    _add_at_ends(added, rng.randint(0, 1), None)
    _add_early(added)
    _add_cancelled(added)
    _add_overtaken(added)
    _add_tied(added)
    added.shared = [rng.randint(added.now + 1, added.end) for _ in range(3)]
    for rule in (_period, _exception_runs, _exception_stops, _weekday_runs, _weekday_stops, _outside_period):
        _add_for_calendar(added, rule)
    if len(added.data["trips"]) == len(data["trips"]):
        return None, []
    return added.data, added.effect


def _add_holidays(added):
    # Kind 3, an item without effect. "A holiday counts as a Sunday", so it changes nothing for a calendar that runs both on
    # Sundays and on the weekday it falls on, or on neither, that has an exception on the day, or whose period leaves it out.
    data, today = added.data, added.now // DAY
    excepted = {(e["calendar"], e["day"]) for e in data["exceptions"]}
    for number in (today - 1, today, today + 1):
        day, weekday = _text(number), WEEKDAYS[date.fromordinal(number).weekday()]
        same = all((weekday in c["weekdays"]) == ("sun" in c["weekdays"]) or (c["id"], day) in excepted
                   or not c["from"] <= day <= c["to"] for c in data["calendars"])
        if same and day not in data["holidays"] and len(data["holidays"]) < 50 and added.rng.random() < 0.5:
            data["holidays"].append(day)


def _add_at_ends(added, offset, delay):
    # Kind 3. "later than now and at most `within` minutes after now", by the expected time, or the planned one if cancelled.
    # Two departures `within` minutes apart, at now and the end or both a minute later: exactly one joins the board.
    if not added.room(1):
        return
    wait = max(delay or 0, 0)
    first, last = added.now + offset - wait, added.end + offset - wait
    day = added.day_of(first, last)
    joins = last if offset == 0 else first
    if added.within < 5 or day is None:
        first = last = joins
        day = added.day_of(first, last)
    line = added.line()
    trip = added.trip(added.calendar(day, day, WEEKDAYS), line, day, first, last, max(added.within, 5), delay)
    added.joins(joins, line, trip, day, None if delay is None else joins + wait)


def _add_early(added):
    # Kind 3. "an early departure is expected at its planned time": planned after the end, it does not join the board.
    if not added.room(1):
        return
    early = added.rng.randint(1, 60)
    planned = added.end + added.rng.randint(1, early)
    day = added.day_of(planned, planned)
    added.trip(added.calendar(day, day, WEEKDAYS), added.line(), day, planned, planned, 60, -early)


def _add_cancelled(added):
    # Kind 3. "Cancelled departures are all kept and don't use up any of the per_line": on a line of their own with one
    # departure that is not cancelled, all join the board.
    if not added.room(2) or added.within < 6:
        return
    every = max(5, (added.within - 1) // (added.per_line + 1))
    count = min(added.per_line + 1, (added.within - 1) // every)
    first, last = added.now + 1, added.now + 1 + (count - 1) * every
    day, other = added.day_of(first, last), added.day_of(added.end, added.end)
    if day is None:
        return
    line = added.line()
    trip = added.trip(added.calendar(day, day, WEEKDAYS), line, day, first, last, every, None)
    for planned in range(first, last + 1, every):
        added.joins(planned, line, trip, day, None)
    trip = added.trip(added.calendar(other, other, WEEKDAYS), line, other, added.end, added.end, 60)
    added.joins(added.end, line, trip, other, added.end)


def _add_overtaken(added):
    # Kind 3. "Of each line, the board keeps the first per_line departures in this order", the order of planned time: a late
    # departure planned first, then per_line others on the line. All but the last one planned join the board.
    first = added.now + 1
    others = first + 1
    last = others + 5 * (added.per_line - 1)
    if not added.room(2) or last >= added.end:
        return
    day, other = added.day_of(first, first), added.day_of(others, last)
    if other is None:
        return
    line, wait = added.line(), min(600, added.end - first)
    trip = added.trip(added.calendar(day, day, WEEKDAYS), line, day, first, first, 60, wait)
    added.joins(first, line, trip, day, first + wait)
    trip = added.trip(added.calendar(other, other, WEEKDAYS), line, other, others, last, 5)
    for planned in range(others, last, 5):
        added.joins(planned, line, trip, other, planned)


def _add_tied(added):
    # Kind 3. "Departures planned for the same moment are ordered by line number, then by trip id, then by service day": two
    # trips of one line depart at one moment, after 24:00 of one service day and, a day later in the timetable, on the next.
    # They are cancelled, and "cancelled departures are all kept", if per_line is too low for all.
    if not added.room(2):
        return
    start, end = added.now + 1, added.end
    night = [m for m in range(start, end + 1) if m % DAY < 360]
    planned = added.rng.choice(night or [start, end])
    day = planned // DAY
    days = [day - 1, day] if night else [day]
    delay = 0 if added.per_line >= 2 * len(days) else None
    line, calendar = added.line(), added.calendar(days[0], day, WEEKDAYS)
    for _ in range(2):
        trip = added.trip(calendar, line, day, planned, planned + (DAY if night else 0), DAY)
        for service_day in days:
            if delay is None:
                added.data["updates"].append({"trip": trip, "day": _text(service_day), "delay": None})
            added.joins(planned, line, trip, service_day, None if delay is None else planned)


def _add_for_calendar(added, rule):
    # Kind 3. One departure planned inside the window. It joins the board if its calendar runs on its service day, which each rule
    # below settles by one sentence of the spec. "An update applies to all departures of its trip on the service day":
    # one for the day before or after it has no effect.
    if not added.room(1):
        return
    planned = added.rng.choice(added.shared)
    day = added.day_of(planned, planned)
    calendar, runs = rule(added, day)
    line = added.line()
    trip = added.trip(calendar, line, day, planned, planned, added.rng.randint(5, DAY))
    # The departure of the day before is planned at `now` or earlier, and must not become late enough to join the board.
    late = min(60, added.now + DAY - planned)
    delay = added.rng.choice([None, added.rng.randint(1, late)]) if late else None
    added.data["updates"].append({"trip": trip, "day": _text(day + added.rng.choice([-1, 1])), "delay": delay})
    if runs:
        added.joins(planned, line, trip, day, planned)


def _period(added, day):
    # "from the day `from` to the day `to`, both included".
    far = added.rng.randint(1, 30)
    start, end = added.rng.choice([(day, day + far), (day - far, day), (day, day)])
    return added.calendar(start, end, WEEKDAYS), True


def _outside_period(added, day):
    # "from the day `from` to the day `to`".
    far = added.rng.randint(1, 30)
    start, end = added.rng.choice([(day + 1, day + far), (day - far, day - 1)])
    return added.calendar(start, end, WEEKDAYS), False


def _exception_runs(added, day):
    # "An exception decides for its calendar and day alone, before weekdays, holidays and the period are looked at."
    start = added.rng.choice([day - 30, day + 1])
    return added.calendar(start, start + 29, added.rng.choice([[], WEEKDAYS]), day, True), True


def _exception_stops(added, day):
    # The same sentence.
    return added.calendar(day - 30, day + 30, WEEKDAYS, day, False), False


def _weekday_runs(added, day):
    # "A calendar runs on its weekdays"; "A holiday counts as a Sunday, whatever weekday it falls on."
    return added.calendar(day - 30, day + 30, [added.weekday(day)]), True


def _weekday_stops(added, day):
    # The same sentences.
    return added.calendar(day - 30, day + 30, [name for name in WEEKDAYS if name != added.weekday(day)]), False


def _compare_added(seed, data, output, changed_output):
    old = {trip["id"] for trip in data["trips"]}
    if [entry for entry in changed_output if entry["trip"] in old] != output:
        return "trips added on lines of their own changed the departures of the other lines"
    new = [row for row in _rows(data, changed_output) if row[2] not in old]
    if sorted(new, key=lambda row: row[:4]) != sorted(_with_added(data, seed)[1], key=lambda row: row[:4]):
        return "of the added trips, other departures joined the board than the spec states"
    return None


# ---- Other window and per_line, other updates ----

def _some_moment(data, rng):
    """A moment inside the window at which some trip may depart, or any moment inside it."""
    now, today = _now(data), _number(data["now"][:10])
    delays = [0, *(u["delay"] for u in data["updates"] if u["delay"] and u["delay"] > 0)]
    for _ in range(20 if data["trips"] else 0):
        trip = rng.choice(data["trips"])
        first, last = _minutes(trip["first"]), _minutes(trip["last"])
        moment = (today + rng.choice([-1, 0, 1])) * DAY + rng.randrange(first, last + 1, trip["every"])
        moment += rng.choice([0, rng.choice(delays)])
        if now < moment <= now + data["within"]:
            return moment
    return rng.randint(now + 1, now + data["within"])


def _other_window(data, rng):
    new = copy.deepcopy(data)
    now, moment = _now(data), _some_moment(data, rng)
    end = now + data["within"]
    start, stop = rng.choice([(now, moment), (moment - 1, end), (moment, end + 1), (now - rng.randint(0, 60), moment),
                              (moment - 1, end + rng.randint(0, 60))])
    stop = min(stop, start + DAY)
    if not "2001" <= _now_text(start)[:4] <= "2098":
        start, stop = now, moment
    new["now"], new["within"] = _now_text(start), stop - start
    new["per_line"] = rng.choice([n for n in (1, 2, 3, 5, 20) if n != data["per_line"]])
    return new


def _other_updates(data, rng):
    if not data["trips"]:
        return None
    new = copy.deepcopy(data)
    today = _number(data["now"][:10])
    updates = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    for trip in rng.sample(data["trips"], min(len(data["trips"]), rng.randint(2, 6))):
        pair = trip["id"], _text(today + rng.choice([-1, 0, 0, 1]))
        delay = rng.choice([None, None, rng.randint(1, 30), rng.randint(1, 600), rng.randint(-60, 0)])
        if pair in updates or len(updates) < 100:
            updates[pair] = delay
    new["updates"] = [{"trip": trip, "day": day, "delay": delay} for (trip, day), delay in updates.items()]
    return new


def _compare_updates(data, output, changed, changed_output):
    old = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    new = {(u["trip"], u["day"]): u["delay"] for u in changed["updates"]}
    touched = {pair: (old.get(pair, 0), delay) for pair, delay in new.items() if old.get(pair, 0) != delay}
    # Kind 3, a change whose whole effect the spec states. "An update applies to all departures of its trip on the service
    # day `day`. A departure with a delay is expected that many minutes after its planned time"; early ones wait.
    for planned, _, trip, day, expected in _rows(changed, changed_output):
        if (trip, day) in touched and expected != _under(planned, touched[trip, day][1]):
            return "a changed update does not show in the departures of its trip and service day"
    return _compare_departures(data, output, changed, changed_output, touched)


def _under(planned, delay):
    return None if delay is None else planned + max(delay, 0)


def _compare_departures(data, output, changed, changed_output, touched):
    # Kind 3. now, within, per_line and updates don't change what is planned. So a departure on one board is on the other as
    # well if its time lies in that window, unless per_line others of its line come before it there and it isn't cancelled.
    old, new = _rows(data, output), _rows(changed, changed_output)
    before = {pair: delays[0] for pair, delays in touched.items()}
    after = {pair: delays[1] for pair, delays in touched.items()}
    return _carried(old, new, changed, after) or _carried(new, old, data, before)


def _carried(rows, others, data, delays):
    now, there = _now(data), set(others)
    last, count = {}, Counter()
    for row in others:
        if row[4] is not None:
            last[row[1]] = max(row[:4], last.get(row[1], row[:4]))
            count[row[1]] += 1
    for planned, line, trip, day, expected in rows:
        if (trip, day) in delays:
            expected = _under(planned, delays[trip, day])
        row = planned, line, trip, day, expected
        if not now < (planned if expected is None else expected) <= now + data["within"] or row in there:
            continue
        if expected is None or count[line] < data["per_line"] or row[:4] < last[line]:
            return "a departure is missing after a change of now, within, per_line or updates that leaves it on the board"
    return None
