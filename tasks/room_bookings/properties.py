"""What must hold for any right answer of room_bookings, without placing the bookings.

Kinds: 1 a fact about the output, 2 a conserved total, 3 how the output follows a change of the input.
"""
import copy
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

KEYS = {"date", "start", "room", "series", "granted", "blocked_by"}


def number(text):
    return date.fromisoformat(text).toordinal()


def text(n):
    return str(date.fromordinal(n))


def clock(n):
    return f"{n // 60:02}:{n % 60:02}"


def minutes(value):
    return int(value[:2]) * 60 + int(value[3:])


def moment(row):
    return number(row["date"]) * 1440 + minutes(row["start"])


def check(data, output):
    if type(output) is not list:
        return "not a list"
    gaps = {room["name"]: room["gap"] for room in data["rooms"]}
    places = {series["id"]: (place, series) for place, series in enumerate(data["series"])}
    count, rooms = Counter(), defaultdict(list)
    for row in output:
        # kind 1 (Output): shape
        if type(row) is not dict or set(row) != KEYS or type(row["granted"]) is not bool:
            return "an entry has the wrong shape"
        if type(row["start"]) is not str or not re.fullmatch("([01][0-9]|2[0-3]):[0-5][0-9]", row["start"]):
            return "start is not a time of day"
        # kind 1 (Output): the series is one of the input, with its room
        if row["series"] not in places or places[row["series"]][1]["room"] != row["room"]:
            return "an entry has a series or room that isn't in the input"
        # kind 1 (Bookings that take place): only open days in the period
        if not data["from"] <= row["date"] <= data["to"] or row["date"] in data["closed"] or text(number(row["date"])) != row["date"]:
            return "a booking is on a closed day or outside the period"
        # kind 1 (Output): only a refused booking names another one
        if row["granted"] != (row["blocked_by"] is None):
            return "granted and blocked_by don't go together"
        place, series = places[row["series"]]
        count[row["series"]] += 1
        # kind 1 (Skipped and moved dates): a booking starts at `start`, or where an entry of `moves` puts it.
        # `ranks` are the places in the order of consideration that it could have, as far as the entry tells
        sources = [move["date"] for move in series["moves"] if (move["to_date"], move["to_start"]) == (row["date"], row["start"])]
        ranks = [(-series["priority"], True, place, day) for day in sources]
        if row["start"] == series["start"]:
            ranks.append((-series["priority"], False, place, row["date"]))
        if not ranks:
            return "a booking starts at a time that is neither that of its series nor of a move"
        begin = moment(row)
        rooms[row["room"]].append((begin, begin + series["minutes"], min(ranks), max(ranks), row))
    # kind 1 (Dates of a series): a bound on the bookings of a series
    if any(places[name][1]["times"] is not None and n > places[name][1]["times"] for name, n in count.items()):
        return "a series has more bookings than `times`"
    # kind 1 (Output): the order
    order = [(row["date"], row["start"], row["room"]) for row in output]
    if order != sorted(order):
        return "the entries are not in order"
    for room, found in rooms.items():
        granted = [one for one in found if one[4]["granted"]]
        for a in found:
            clashing = [b for b in granted if b is not a and a[0] < b[1] + gaps[room] and b[0] < a[1] + gaps[room]]
            if a[4]["granted"]:
                # kind 1 (Who gets the room): granted bookings never clash
                if clashing:
                    return "two granted bookings clash"
                continue
            # kind 1 (Who gets the room): a refused booking clashes with a granted one of the series it names, and that
            # one could have been considered before it
            named = [b for b in clashing if b[4]["series"] == a[4]["blocked_by"] and b[2] < a[3]]
            if not named:
                return "a refused booking is not blocked by the series it names"
            # kind 1 (Output): a bound; the one named doesn't start after another one of a higher priority that clashes
            if any(b[0] < min(named)[0] and b[2][0] < a[2][0] for b in clashing):
                return "a refused booking doesn't name the earliest one it clashes with"
    return None


# ---- changes ----

def is_never(series, n):
    """True if one rule of the spec alone says that the day is not a date of the series."""
    first, day = date.fromisoformat(series["first"]), date.fromordinal(n)
    if n < first.toordinal() or series["stop"] and n >= number(series["stop"]):
        return True
    if series["repeat"] == "monthly":
        return day.day != first.day
    weeks = (n - day.weekday() - first.toordinal() + first.weekday()) // 7
    return day.isoweekday() not in series["weekdays"] or weeks % series["every"] != 0


def sure_dates(series):
    """Some days that are certainly dates: `first`, and the days whole numbers of `every` after it."""
    first, found = date.fromisoformat(series["first"]), []
    if series["repeat"] == "weekly" and first.isoweekday() not in series["weekdays"]:
        return []
    for k in range(12):
        if series["repeat"] == "weekly":
            day = first + timedelta(7 * series["every"] * k)
        else:
            month = first.year * 12 + first.month - 1 + k * series["every"]
            try:
                day = date(month // 12, month % 12 + 1, first.day)
            except ValueError:
                continue
        most = 1 + k * max(1, len(series["weekdays"]))  # so many dates at most up to this one
        if (not series["stop"] or str(day) < series["stop"]) and (series["times"] is None or most <= series["times"]):
            found.append(str(day))
    return found


def plain_dates(data, series):
    """The sure dates that have a booking on the day itself, one that takes place."""
    other = {*series["skip"], *(move["date"] for move in series["moves"]), *data["closed"]}
    return [day for day in sure_dates(series) if data["from"] <= day <= data["to"] and day not in other]


def same(data, rng):
    """Many edits at once, none of which has an effect."""
    new = copy.deepcopy(data)
    begin, end = number(data["from"]), number(data["to"])
    levels = sorted({series["priority"] for series in data["series"]})
    levels = dict(zip(levels, sorted(rng.sample(range(1, 10), len(levels)))))
    for old, series in zip(data["series"], new["series"]):
        moved = {move["date"] for move in old["moves"]}
        # Skipped and moved dates: a date that is skipped and moved is skipped, so its move doesn't matter
        series["moves"] = [move for move in old["moves"] if move["date"] not in old["skip"] or rng.random() < 0.3]
        for day in old["skip"]:
            if day not in moved and rng.random() < 0.5:
                series["moves"].append({"date": day, "to_date": text(rng.randint(begin, end)), "to_start": old["start"]})
        used = {move["date"] for move in series["moves"]} | moved
        # Skipped and moved dates: entries for days that are not dates have no effect
        days = [n for n in range(begin, end + 1) if is_never(old, n)]
        days = rng.sample(days, min(4, len(days)))
        first = number(old["first"])
        days += [n for n in (number(old["stop"]) if old["stop"] else first - 1, first - 1, first - 7) if is_never(old, n)]
        for n in dict.fromkeys(days):
            if text(n) not in used and len(series["moves"]) < 20 and rng.random() < 0.6:
                series["moves"].append({"date": text(n), "to_date": text(rng.randint(begin, end)),
                                        "to_start": rng.choice([old["start"], "12:00"])})
            if text(n) not in old["skip"] and len(series["skip"]) < 20 and rng.random() < 0.4:
                series["skip"].append(text(n))
        # Dates of a series: `first` says in which week the series begins, so within the week it may be any day, as long as
        # no weekday of the series lies between the two
        if old["repeat"] == "weekly":
            monday = first - date.fromordinal(first).weekday()
            may = [n for n in range(monday, monday + 7) if not any(
                date.fromordinal(day).isoweekday() in old["weekdays"] for day in range(min(n, first), max(n, first)))]
            series["first"] = text(rng.choice(may))
        # Who gets the room: only the order of the priorities matters
        series["priority"] = levels[old["priority"]]
        for name in ("weekdays", "skip", "moves"):
            rng.shuffle(series[name])
    # Bookings that take place: days outside the period don't matter
    for n in (begin - 1, end + 1):
        if text(n) not in new["closed"] and len(new["closed"]) < 50:
            new["closed"].append(text(n))
    rng.shuffle(new["closed"])
    rng.shuffle(new["rooms"])
    return new


def dates_changed(data, rng):
    """For some series, a date is skipped or moved."""
    new = copy.deepcopy(data)
    begin, end = number(data["from"]), number(data["to"])
    for old, series in zip(data["series"], new["series"]):
        days = plain_dates(data, old)
        for day in rng.sample(days, min(len(days), 2)):
            if rng.random() < 0.4 and len(series["skip"]) < 20:
                series["skip"].append(day)
            elif len(series["moves"]) < 20:
                target = rng.choice([number(day), rng.randint(begin, end), end + 1, rng.randint(begin, end)])
                if old["stop"] and data["from"] <= old["stop"] <= data["to"] and rng.random() < 0.6:
                    target = rng.randint(number(old["stop"]), end)
                series["moves"].append({"date": day, "to_date": text(target),
                                        "to_start": rng.choice([old["start"], clock(rng.randrange(1440))])})
    return new


def shorter(data, rng):
    """The period begins later or ends earlier, or a day is closed."""
    new = copy.deepcopy(data)
    begin, end = number(data["from"]), number(data["to"])
    if rng.random() < 0.5:
        begin = rng.randint(begin, end)
        end = rng.randint(begin, end)
        new["from"], new["to"] = text(begin), text(end)
    days = [text(n) for n in range(begin, end + 1) if text(n) not in data["closed"]]
    new["closed"] += rng.sample(days, min(len(days), 2, 50 - len(data["closed"])))
    return new


# Dates of a new series. Days are counted from a Monday:
# (first, weekdays, every, times, stop, skip, {moved from: to}, the days it is held on)
DATES = [
    (2, [1, 5], 2, 3, None, [], {}, [4, 14, 18]),
    (2, [3, 1], 2, None, 16, [], {}, [2, 14]),
    (4, [2, 5], 3, 3, None, [4], {}, [22, 25]),
    (0, [7], 2, 2, None, [], {}, [6, 20]),
    (6, [7, 1], 2, 3, None, [], {}, [6, 14, 20]),
    (3, [4], 1, None, 10, [], {3: 12}, [12]),
    (1, [2], 1, 2, None, [1], {1: 5, 2: 6}, [8]),
    (5, [1, 2], 1, 2, None, [], {15: 16}, [7, 8]),
    (1, [2, 3], 1, 3, 30, [2], {8: 8}, [1, 8]),
]


def added(data, rng):
    """Two new rooms: in one, series tried for their dates; in the other, bookings tried against each other on one day."""
    if len(data["rooms"]) > 8 or len(data["series"]) > 13 or "new" in str(data):
        return None
    new = copy.deepcopy(data)
    begin, end = number(data["from"]), number(data["to"])
    monday = begin - date.fromordinal(begin).weekday() + 7 * rng.randint(0, 1)
    gap, long = rng.randint(1, 120), rng.randint(1, 600)
    new["rooms"] += [{"name": "newdates", "gap": 0}, {"name": "newclash", "gap": gap}]

    def series(name, room, first, weekdays, **more):
        return {"id": name, "room": room, "priority": 5, "first": text(first), "repeat": "weekly", "every": 1, "weekdays": weekdays,
                "times": None, "stop": None, "start": "10:00", "minutes": 30, "skip": [], "moves": []} | more

    for n, case in enumerate(rng.sample(range(len(DATES)), 3)):
        first, weekdays, every, times, stop, skip, moves, _ = DATES[case]
        start = clock(480 + 60 * n)
        new["series"].append(series(
            "newdates" + chr(97 + case), "newdates", monday + first, weekdays, every=every, times=times,
            stop=None if stop is None else text(monday + stop), start=start, skip=[text(monday + day) for day in skip],
            moves=[{"date": text(monday + a), "to_date": text(monday + b), "to_start": start} for a, b in moves.items()]))
    days = [n for n in range(begin, end) if text(n) not in data["closed"] and text(n + 1) not in data["closed"]]
    if days:
        # `newa` is granted. `newb` begins just after it and the gap, or a minute earlier; the times may cross midnight.
        # `newc` is held at the time of `newa`, but was moved there, or comes later in `series`, or has a lower priority
        day, start = rng.choice(days), rng.choice([rng.randint(0, 700), 1439 - rng.randrange(long)])
        second = start + long + gap - rng.randint(0, 1)
        third = rng.choice([{"priority": 4}, {}, {"moves": [{"date": text(day), "to_date": text(day), "to_start": clock(start)}]}])
        one = series("newa", "newclash", day, [date.fromordinal(day).isoweekday()], times=1, start=clock(start), minutes=long)
        other = series("newb", "newclash", day + second // 1440, [date.fromordinal(day + second // 1440).isoweekday()], times=1,
                       start=clock(second % 1440), minutes=1, priority=4)
        last = one | {"id": "newc"} | third
        new["series"] += [last, one, other] if third.get("moves") or third.get("priority") else [one, last, other]
    return new


def changes(data, rng):
    made = [same, added, dates_changed]
    if rng.random() < 0.4:
        made.append(shorter)
    rng.shuffle(made)
    made = [(change.__name__, change(data, rng)) for change in made]
    return [(name, new) for name, new in made if new and new != data]


def compare(name, data, output, changed, changed_output):
    return globals()["compare_" + name](data, output, changed, changed_output)


def held(output):
    return Counter((row["date"], row["start"], row["series"]) for row in output)


def compare_same(data, output, changed, changed_output):
    # kind 3: no edit made may have an effect; the rules are named in same()
    return None if output == changed_output else "a change without effect changed the answer"


def compare_dates_changed(data, output, changed, changed_output):
    expected = held(output)
    for old, series in zip(data["series"], changed["series"]):
        skipped = [day for day in series["skip"] if day not in old["skip"]]
        moved = [move for move in series["moves"] if move not in old["moves"]]
        # kind 3 (Skipped and moved dates): a skipped date loses its booking, and no other date comes in for it
        # kind 3 (Skipped and moved dates): a moved booking is held at its new time instead, whether or not that is
        # before `stop`, unless the new day is closed or outside the period
        for day in skipped + [move["date"] for move in moved]:
            place = day, old["start"], old["id"]
            if not expected[place]:
                return "a date of a series has no booking"
            expected[place] -= 1
        for move in moved:
            if data["from"] <= move["to_date"] <= data["to"] and move["to_date"] not in data["closed"]:
                expected[move["to_date"], move["to_start"], old["id"]] += 1
    return None if +expected == held(changed_output) else "skipping or moving dates did more or less than that"


def compare_shorter(data, output, changed, changed_output):
    # kind 3 (Bookings that take place): just the bookings on days now closed or outside the period are gone
    left = {place: n for place, n in held(output).items()
            if changed["from"] <= place[0] <= changed["to"] and place[0] not in changed["closed"]}
    return None if left == held(changed_output) else "a shorter period or a closed day changed the bookings on other days"


def compare_added(data, output, changed, changed_output):
    # kind 3 (Who gets the room): bookings clash within a room only, so new rooms change nothing for the others
    if [row for row in changed_output if not row["room"].startswith("new")] != output:
        return "series in a new room changed the others"
    first = {series["id"]: series for series in changed["series"]}
    # kind 3 (Dates of a series, Skipped and moved dates): each new series is held on the days written next to it in DATES
    for name, series in first.items():
        if series["room"] == "newdates":
            case = DATES[ord(name[-1]) - 97]
            days = [text(number(series["first"]) - case[0] + day) for day in case[-1]]
            days = [day for day in days if changed["from"] <= day <= changed["to"] and day not in changed["closed"]]
            if [row["date"] for row in changed_output if row["series"] == name] != days:
                return "a new series is not held on its days"
    if "newa" not in first:
        return None
    # kind 3 (Who gets the room): `newa` comes first; `newc`, at the same time, is refused because of it; `newb` is
    # refused only if fewer than `gap` minutes lie between them
    rows = {row["series"]: row["blocked_by"] for row in changed_output if row["room"] == "newclash"}
    one, other = first["newa"], first["newb"]
    between = moment({"date": other["first"], "start": other["start"]}) - moment({"date": one["first"], "start": one["start"]})
    near = between - one["minutes"] < changed["rooms"][-1]["gap"]
    if rows != {"newa": None, "newc": "newa", "newb": "newa" if near else None}:
        return "the new room is not given to the right bookings"
    return None
