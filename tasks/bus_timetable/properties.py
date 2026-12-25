"""What must hold for any right answer of bus_timetable, without working the board out.

Kinds: 1 a fact about the output, 2 a conserved total, 3 how the output follows a change of the input.
Moments are minutes since midnight at the start of the day of `now`. The board spans at most 1440 minutes, so a time of day
on it stands for one moment only; that is how the output is read here.
"""
import copy
from collections import defaultdict
from datetime import date, timedelta

NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
KEYS = {"line", "trip", "day", "planned", "expected"}


def minutes(text):
    return int(text[:2]) * 60 + int(text[3:])


def clock(n):
    return f"{n // 60:02}:{n % 60:02}"


def is_clock(text):
    return type(text) is str and len(text) == 5 and text[2] == ":" and (text[:2] + text[3:]).isdigit() and (
        minutes(text) < 1440 and int(text[3:]) < 60)


def frame(data):
    return date.fromisoformat(data["now"][:10]), minutes(data["now"][11:])


def moments(data, row):
    """(planned, due) of an entry, read from the entry itself."""
    now = frame(data)[1]
    shown = row["planned"] if row["expected"] is None else row["expected"]
    due = now + 1 + (minutes(shown) - now - 1) % 1440
    return due - (minutes(shown) - minutes(row["planned"])) % 1440, due


def key(row):
    return row["trip"], row["day"], row["planned"]


def check(data, output):
    today, now = frame(data)
    end = now + data["within"]
    if type(output) is not list:
        return "not a list"
    trips = {trip["id"]: trip for trip in data["trips"]}
    updates = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    order, runs, shown = [], defaultdict(list), defaultdict(int)
    for row in output:
        # kind 1 (Output): the shape of an entry, and its trip is one of the input, with its line
        if type(row) is not dict or set(row) != KEYS or type(row["line"]) is not int:
            return "an entry has the wrong shape"
        if not is_clock(row["planned"]) or not (row["expected"] is None or is_clock(row["expected"])):
            return "planned or expected is not a time of day"
        trip = trips.get(row["trip"])
        if trip is None or trip["line"] != row["line"]:
            return "an entry has a trip or line that isn't in the input"
        planned, due = moments(data, row)
        # kind 1 (The board): nothing on the board is due outside its span
        if not now < due <= end:
            return "an entry is not due while the board looks"
        offset = (date.fromisoformat(row["day"]) - today).days
        if row["day"] != str(today + timedelta(offset)):
            return "day is not a date"
        # kind 1 (Departures): a departure is in the service times of its trip, a whole number of steps after `first`
        service = planned - offset * 1440
        if not minutes(trip["first"]) <= service <= minutes(trip["last"]):
            return "an entry is planned outside the service times of its trip"
        if (service - minutes(trip["first"])) % trip["every"]:
            return "an entry is planned between two departures"
        # kind 1 (Departures): without an update that says so, nothing is cancelled or late
        delay = updates.get((row["trip"], row["day"]), 0)
        if row["expected"] is None and delay is not None:
            return "cancelled without an update that says so"
        if due > planned and delay is not None and delay <= 0:
            return "late without a delay"
        order.append((planned, row["line"], row["trip"], row["day"]))
        runs[row["trip"], row["day"]].append((service, due))
        shown[row["line"]] += row["expected"] is not None
    # kind 1 (The board): the order, and no departure twice
    if any(a >= b for a, b in zip(order, order[1:])):
        return "the entries are not in the order of the board"
    # kind 1 (The board): a bound on the entries per line
    if any(n > data["per_line"] for n in shown.values()):
        return "a line has more than per_line departures"
    # kind 1 (Departures, The board): all departures of a trip on a day are equally late, and they follow each other
    # every `every` minutes without a hole; the limit cuts only at the end, and only if the line is full
    for (name, day), found in runs.items():
        trip = trips[name]
        every, open_end = trip["every"], updates.get((name, day), 0) is None or shown[trip["line"]] < data["per_line"]
        if len({due - service for service, due in found}) > 1:
            return "departures of one trip and day have different delays"
        if any(b[0] - a[0] != every for a, b in zip(found, found[1:])):
            return "a departure is missing between two others of its trip"
        if found[0][0] - every >= minutes(trip["first"]) and found[0][1] - every > now:
            return "a departure is missing before the first one shown of its trip"
        if open_end and found[-1][0] + every <= minutes(trip["last"]) and found[-1][1] + every <= end:
            return "a departure is missing after the last one shown of its trip"
    return None


# ---- changes ----

def restated(calendar, day, holidays):
    """What the calendar's own weekdays, period and the holidays say about a day."""
    weekday = "sun" if str(day) in holidays else NAMES[day.weekday()]
    return calendar["from"] <= str(day) <= calendar["to"] and weekday in calendar["weekdays"]


def same(data, rng):
    """Many edits at once, none of which has an effect."""
    new = copy.deepcopy(data)
    today, _ = frame(data)
    days = [today + timedelta(n) for n in (-1, 0, 1)]  # no other service day reaches the board
    fixed = {(e["calendar"], e["day"]) for e in data["exceptions"]}
    for calendar in new["calendars"]:
        free = [day for day in days if (calendar["id"], str(day)) not in fixed]
        if not free:
            # Service days: an exception is looked at before weekdays, holidays and the period
            calendar["weekdays"] = [name for name in NAMES if rng.random() < 0.5]
            start = today + timedelta(rng.randint(-60, 60))
            calendar["from"], calendar["to"] = str(start), str(start + timedelta(rng.randint(0, 60)))
            continue
        # Service days: a weekday that none of the days counts as doesn't matter
        used = {"sun" if str(day) in data["holidays"] else NAMES[day.weekday()] for day in free}
        for name in NAMES:
            if name not in used and rng.random() < 0.5:
                calendar["weekdays"] = [n for n in NAMES if (n in calendar["weekdays"]) != (n == name)]
        # Service days: an exception that says what holds anyway changes nothing
        for day in free:
            if rng.random() < 0.5:
                new["exceptions"].append({"calendar": calendar["id"], "day": str(day),
                                          "runs": restated(calendar, day, data["holidays"])})
    # Service days: a holiday counts as a Sunday, so on a Sunday it changes nothing
    for n in (-1, 0, 1, 2, 3, 4, 5):
        day = str(today + timedelta(n))
        if (today + timedelta(n)).weekday() == 6 and day not in new["holidays"]:
            new["holidays"].append(day)
    for trip in new["trips"]:
        first, last, every = minutes(trip["first"]), minutes(trip["last"]), trip["every"]
        final = last - (last - first) % every
        # Departures: the final departure is the latest one not after `last`, wherever `last` is up to the next one
        trip["last"] = clock(final if last != final else min(1799, final + rng.randint(0, every - 1)))
        if final == first:  # a single departure: `every` doesn't matter if it reaches past `last`
            trip["every"] = rng.randint(max(5, minutes(trip["last"]) - first + 1), 1440)
    # Departures: early departures wait, so being early is like having no update
    kept = []
    for update in new["updates"]:
        if update["delay"] is not None and update["delay"] <= 0:
            if rng.random() < 0.4:
                continue
            update["delay"] = rng.randint(-60, 0)
        kept.append(update)
    new["updates"] = kept
    for name in ("calendars", "exceptions", "holidays", "trips", "updates"):  # Input: in no particular order
        rng.shuffle(new[name])
    return new


def added(data, rng):
    """New trips with one departure each, on calendars of their own. Their ids say whether they belong on the board."""
    new = copy.deepcopy(data)
    today, now = frame(data)
    end, holidays = now + data["within"], data["holidays"]
    lines = [trip["line"] for trip in data["trips"]] or [5]
    free = [n for n in range(1, 1000) if n not in lines]
    cases = [("cancelled", now + data["within"], 1), ("cancelled", now + 1, 1), ("cancelled", now, 0),
             ("late", now + 1, 1), ("late", end, 1), ("late", now, 0), ("late", end + 1, 0),
             ("plain", now + 1, 1), ("plain", end, 1), ("plain", now, 0), ("plain", end + 1, 0), ("early", now + 1, 1),
             ("early", now, 0), ("off", now + 1, 0), ("off", end, 0)]
    for n, (what, due, on) in enumerate([cases[0], cases[1], *rng.sample(cases[2:], 5)]):
        delay = {"cancelled": None, "late": rng.choice([1, 30, 600, rng.randint(1, 600)]),
                 "early": -rng.randint(1, 60)}.get(what, 0)
        planned = due - max(0, delay or 0)
        offset = rng.choice([o for o in (-1, 0, 1) if 0 <= planned - o * 1440 <= 1799])
        day, name = today + timedelta(offset), f"new{'yes' if on else 'no'}{chr(97 + n)}"
        weekday, festive = NAMES[day.weekday()], str(day) in holidays
        calendar = {"id": f"new{chr(97 + n)}", "weekdays": ["sun" if festive else weekday], "from": str(day), "to": str(day)}
        exception = {"calendar": calendar["id"], "day": str(day), "runs": what != "off"}
        if what == "off":  # does not run: by exception, after or before the period, or as a holiday that is no Sunday
            ways = ["exception", "after", "before"] + ["holiday"] * (festive and weekday != "sun")
            way = rng.choice(ways)
            if way == "exception":
                new["exceptions"].append(exception)
            elif way == "after":
                calendar["from"], calendar["to"] = str(day - timedelta(9)), str(day - timedelta(1))
            elif way == "before":
                calendar["from"], calendar["to"] = str(day + timedelta(1)), str(day + timedelta(9))
            else:
                calendar["weekdays"] = [other for other in NAMES if other != "sun"]
        elif rng.random() < 0.4:  # runs by exception alone, outside its period
            new["exceptions"].append(exception)
            calendar["weekdays"] = []
            calendar["from"] = calendar["to"] = str(day + timedelta(rng.choice([-3, 3])))
        new["calendars"].append(calendar)
        time = clock(planned - offset * 1440)
        line = rng.choice(lines) if what == "cancelled" else free.pop(rng.randrange(len(free)))
        new["trips"].append({"id": name, "line": line, "calendar": calendar["id"], "first": time, "last": time,
                             "every": rng.randint(5, 1440)})
        if what in ("cancelled", "late", "early"):
            new["updates"].append({"trip": name, "day": str(day), "delay": delay})
    return new


def limit(data, rng):
    new = copy.deepcopy(data)
    new["per_line"] = 20 if data["per_line"] < 20 and rng.random() < 0.7 else rng.choice(
        [n for n in (1, 2, 3, 5) if n != data["per_line"]])
    return new


def later(data, rng):
    """`now` and all service times move by the same number of minutes, and lines get new numbers in the same order."""
    new = copy.deepcopy(data)
    today, now = frame(data)
    low = -min([minutes(trip["first"]) for trip in data["trips"]] or [0])
    high = 1799 - max([minutes(trip["last"]) for trip in data["trips"]] or [1799])
    if low == high:
        return None
    over = [n for n in range(low, high + 1) if n and (now + n) // 1440]
    by = rng.choice(over if over and rng.random() < 0.8 else [n for n in range(low, high + 1) if n])
    new["now"] = f"{today + timedelta((now + by) // 1440)} {clock((now + by) % 1440)}"
    for trip in new["trips"]:
        trip["first"], trip["last"] = clock(minutes(trip["first"]) + by), clock(minutes(trip["last"]) + by)
    numbers = sorted({trip["line"] for trip in data["trips"]})
    renamed = dict(zip(numbers, sorted(rng.sample(range(1, 1000), len(numbers)))))
    for trip in new["trips"]:
        trip["line"] = renamed[trip["line"]]
    return new


def span(data, rng):
    """The board ends at another moment, or begins later and ends at the same one."""
    new = copy.deepcopy(data)
    if rng.random() < 0.5 and data["within"] > 1:
        by = rng.randint(1, data["within"] - 1)
        today, now = frame(data)
        new["now"] = f"{today + timedelta((now + by) // 1440)} {clock((now + by) % 1440)}"
        new["within"] -= by
    else:
        new["within"] = rng.choice([n for n in (rng.randint(1, 1440), 1440, max(1, data["within"] // 2)) if n != data["within"]]
                                   or [1])
    return new


def delay(data, rng):
    """Some trips get later by a number of minutes, or are cancelled."""
    new = copy.deepcopy(data)
    today, _ = frame(data)
    known = {(u["trip"], u["day"]): u for u in new["updates"]}
    for trip in data["trips"]:
        for n in (-1, 0, 1):
            day = str(today + timedelta(n))
            update = known.get((trip["id"], day))
            if rng.random() < 0.3 and (update is None or update["delay"] is not None and update["delay"] <= 500):
                if update is None:
                    update = {"trip": trip["id"], "day": day, "delay": 0}
                    new["updates"].append(update)
                update["delay"] = None if rng.random() < 0.4 else max(update["delay"], 0) + rng.randint(1, 30)
    return new


def changes(data, rng):
    made = [("same", same(data, rng)), ("added", added(data, rng))]
    for change in rng.sample([limit, later, span, delay], 2):
        new = change(data, rng)
        if new is not None and new != data:
            made.append((change.__name__, new))
    rng.shuffle(made)
    return made


def compare(name, data, output, changed, changed_output):
    return globals()["compare_" + name](data, output, changed, changed_output)


def compare_same(data, output, changed, changed_output):
    # kind 3: nothing that changed may have an effect; the rules are named in same()
    return None if output == changed_output else "a change without effect changed the board"


def compare_added(data, output, changed, changed_output):
    # kind 3 (The board): new cancelled trips use up nothing, the others have lines of their own, so the rest stays
    if [row for row in changed_output if not row["trip"].startswith("new")] != output:
        return "new trips changed the entries of the others"
    # kind 3 (The board, Service days): each new trip has one departure, on the board or just outside by the rule tried
    found = [row["trip"] for row in changed_output if row["trip"].startswith("new")]
    if sorted(found) != sorted(trip["id"] for trip in changed["trips"] if trip["id"].startswith("newyes")):
        return "a new trip is missing or should not be on the board"
    return None


def by_line(rows):
    lines = defaultdict(list)
    for row in rows:
        if row["expected"] is not None:
            lines[row["line"]].append(row)
    return lines


def compare_limit(data, output, changed, changed_output):
    # kind 3 (The board): the limit only says how many of a line's departures are kept from the front
    small, big = (output, changed_output) if data["per_line"] < changed["per_line"] else (changed_output, output)
    most = min(data["per_line"], changed["per_line"])
    few, many = by_line(small), by_line(big)
    if few.keys() != many.keys() or any(few[line] != many[line][:most] for line in many):
        return "another limit doesn't keep the first departures of a line"
    # kind 3 (The board): cancelled departures are all kept, whatever the limit
    if [row for row in small if row["expected"] is None] != [row for row in big if row["expected"] is None]:
        return "the limit changed the cancelled departures"
    return None


def compare_later(data, output, changed, changed_output):
    # kind 3 (Service days): everything moves along, and the service day stays
    by = (minutes(changed["now"][11:]) - minutes(data["now"][11:])) % 1440
    lines = {trip["id"]: trip["line"] for trip in changed["trips"]}
    moved = [{"line": lines[row["trip"]], "trip": row["trip"], "day": row["day"],
              "planned": clock((minutes(row["planned"]) + by) % 1440),
              "expected": None if row["expected"] is None else clock((minutes(row["expected"]) + by) % 1440)}
             for row in output]
    return None if moved == changed_output else "a later now with later service times doesn't give the same board"


def compare_span(data, output, changed, changed_output):
    # kind 3 (The board): a departure on the wider board that is due in the narrower span is on the narrower board,
    # and one on the narrower board is missing from the wider one only if its line is full there
    today, now = frame(data)
    other_day, other = frame(changed)
    shift = (other_day - today).days * 1440
    a = (now, now + data["within"], output, data, 0)
    b = (other + shift, other + shift + changed["within"], changed_output, changed, shift)
    narrow, wide = (a, b) if b[0] <= a[0] and b[1] >= a[1] else (b, a)
    inside, count = [], defaultdict(int)
    for row in wide[2]:
        count[row["line"]] += row["expected"] is not None
        if narrow[0] < moments(wide[3], row)[1] + wide[4] <= narrow[1]:
            inside.append(row)
    if any(row not in narrow[2] for row in inside):
        return "a departure is missing from the board with the shorter span"
    for row in narrow[2]:
        if row not in inside and (row["expected"] is None or count[row["line"]] < data["per_line"]):
            return "a departure is missing from the board with the longer span"
    return None


def compare_delay(data, output, changed, changed_output):
    old = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    new = {(u["trip"], u["day"]): u["delay"] for u in changed["updates"]}
    before, after = {key(row): row for row in output}, {key(row): row for row in changed_output}
    touched = {trip["line"] for trip in data["trips"] for (name, day) in new
               if name == trip["id"] and new[name, day] != old.get((name, day), 0)}
    # kind 3 (The board): the lines of the other trips stay as they are
    if [r for r in output if r["line"] not in touched] != [r for r in changed_output if r["line"] not in touched]:
        return "a delay changed another line"
    for place, row in before.items():
        was, now = old.get(place[:2], 0), new.get(place[:2], 0)
        late = max(0, was or 0)
        if now is None and was is not None and late == 0:
            # kind 3 (The board): a cancelled departure stays on the board at its planned time, without an expected one
            if after.get(place, row)["expected"] is not None or place not in after:
                return "a cancelled departure is not shown as cancelled"
        elif now is not None and place in after:
            # kind 3 (Departures): the expected time moves by as much as the delay
            moved = (minutes(after[place]["expected"]) - minutes(row["expected"])) % 1440
            if moved != max(0, now) - late:
                return "the expected time didn't move with the delay"
    return None
