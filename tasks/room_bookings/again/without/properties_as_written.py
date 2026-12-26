"""Properties of right answers to spec.md. Each has its kind (1, 2 or 3) and the rule of the spec it rests on."""
import json
from collections import Counter
from datetime import date, timedelta

DAY = timedelta(days=1)
KEYS = {"date", "start", "room", "series", "granted", "blocked_by"}


def check(data, output):
    if not isinstance(output, list):
        return "the output is not a list"
    for fact in (shape, names, days, possible, numbers, order, granted_apart, blockers):
        if reason := fact(data, output):
            return reason
    return None


# Kind 1, shape. "Objects have exactly the keys shown"; blocked_by is null for a granted booking and an id for a refused one.
def shape(data, output):
    for entry in output:
        if not isinstance(entry, dict) or set(entry) != KEYS:
            return f"an entry needs exactly the keys shown: {entry}"
        if not all(isinstance(entry[key], str) for key in ("date", "start", "room", "series")):
            return f"date, start, room and series must be text: {entry}"
        if type(entry["granted"]) is not bool:
            return f"granted must be true or false: {entry}"
        if entry["granted"] != (entry["blocked_by"] is None):
            return f"blocked_by is null for granted bookings only: {entry}"
    return None


# Kind 1, names that occur in the input. `series` is an id, booked for a room of the input that is the one of that series.
def names(data, output):
    pairs = {(one["id"], one["room"]) for one in data["series"]}
    for entry in output:
        if (entry["series"], entry["room"]) not in pairs:
            return f"no series of that id has that room: {entry}"
    return None


# Kind 1, bounds. "Bookings whose day is closed or outside the period are dropped."
def days(data, output):
    for entry in output:
        if not data["from"] <= entry["date"] <= data["to"] or entry["date"] in data["closed"]:
            return f"the day is closed or outside the period: {entry}"
    return None


# Kind 1, bounds. A booking that is not moved starts at `start`, on a day from `first` on and before `stop`, that is not in
# `skip` or moved away, on one of the `weekdays` or the day of the month of `first`. Any other is where a move puts it.
def possible(data, output):
    series = {one["id"]: one for one in data["series"]}
    for entry in output:
        one = series[entry["series"]]
        if not _may_be_unmoved(one, entry["date"], entry["start"]) and not _moves_to(one, entry["date"], entry["start"]):
            return f"the series can have no booking then: {entry}"
    return None


# Kind 1, length and no repeats. A series has one booking for each of its dates, and at most `times` dates. Two of its
# bookings start at the same moment only if a move put one there.
def numbers(data, output):
    count = Counter(entry["series"] for entry in output)
    places = Counter((entry["series"], entry["date"], entry["start"]) for entry in output)
    series = {one["id"]: one for one in data["series"]}
    for name, number in count.items():
        if series[name]["times"] is not None and number > series[name]["times"]:
            return f"{name} has {number} bookings, more than its times"
    for (name, day, start), number in places.items():
        if number > _may_be_unmoved(series[name], day, start) + _moves_to(series[name], day, start):
            return f"{name} has {number} bookings on {day} at {start}"
    return None


# Kind 1, order. By date, start and room; entries equal in these are in the order considered, so by falling priority.
def order(data, output):
    priority = {one["id"]: one["priority"] for one in data["series"]}
    keys = [(entry["date"], entry["start"], entry["room"], -priority[entry["series"]]) for entry in output]
    for one, two in zip(keys, keys[1:]):
        if one > two:
            return f"entries out of order: {one[:3]} before {two[:3]}"
    return None


# Kind 1, a fact about the output. "A booking is granted if it clashes with none of the bookings granted before it", so no
# two granted bookings clash.
def granted_apart(data, output):
    gaps, spans = _spans(data, output)
    for room in gaps:
        held = sorted((*spans[i], entry["series"]) for i, entry in enumerate(output)
                      if entry["granted"] and entry["room"] == room)
        for one, two in zip(held, held[1:]):
            if two[0] < one[1] + gaps[room]:
                return f"two granted bookings of {room} clash: {one[2]} and {two[2]}"
    return None


# Kind 1, a fact about the output. `blocked_by` is the series of a granted booking that the refused one clashed with. That
# one was considered before it, so its priority is not lower.
def blockers(data, output):
    gaps, spans = _spans(data, output)
    priority = {one["id"]: one["priority"] for one in data["series"]}
    for i, entry in enumerate(output):
        if entry["granted"]:
            continue
        name, gap = entry["blocked_by"], gaps[entry["room"]]
        if not any(other["granted"] and other["series"] == name and other["room"] == entry["room"]
                   and spans[j][0] < spans[i][1] + gap and spans[i][0] < spans[j][1] + gap
                   for j, other in enumerate(output)):
            return f"no granted booking of the series in blocked_by clashes with {entry}"
        if priority[name] < priority[entry["series"]]:
            return f"blocked by a series of lower priority: {entry}"
    return None


def _may_be_unmoved(one, day, start):
    if start != one["start"] or day < one["first"] or (one["stop"] and day >= one["stop"]) or day in one["skip"]:
        return False
    return day not in {move["date"] for move in one["moves"]} and _day_fits(one, _date(day))


def _day_fits(one, day):
    return day.isoweekday() in one["weekdays"] if one["repeat"] == "weekly" else day.day == _date(one["first"]).day


def _moves_to(one, day, start):
    return sum(move["to_date"] == day and move["to_start"] == start and move["date"] not in one["skip"]
               for move in one["moves"])


def _spans(data, output):
    minutes = {one["id"]: one["minutes"] for one in data["series"]}
    begins = [_date(e["date"]).toordinal() * 1440 + int(e["start"][:2]) * 60 + int(e["start"][3:]) for e in output]
    return ({room["name"]: room["gap"] for room in data["rooms"]},
            [(begin, begin + minutes[entry["series"]]) for begin, entry in zip(begins, output)])


def _date(text):
    return date.fromisoformat(text)


# ---------------------------------------------------------------------------------------------------------------- changes


def changes(data, rng):
    made = [("same bookings", _same(data, rng))]
    if data["series"]:
        made.append(("other dates", _other_dates(data, rng)))
    third = [("fewer days", _fewer_days(data, rng))]
    if (ahead := _put_ahead(data, rng)) is not None:
        third.append(("put ahead", ahead))
    made.append(rng.choice(third))
    return [(name, changed) for name, changed in made if changed != data]


def compare(name, data, output, changed, changed_output):
    how = {"same bookings": _compare_same, "other dates": _compare_dates, "fewer days": _compare_days,
           "put ahead": _compare_ahead}[name]
    reason = how(data, output, changed, changed_output)
    return f"{name}: {reason}" if reason else None


def _copy(data):
    return json.loads(json.dumps(data))


def _all_dates(data):
    dates = [data["from"], data["to"], *data["closed"]]
    for one in data["series"]:
        dates += [one["first"], *one["skip"], *([one["stop"]] if one["stop"] else [])]
        dates += [move[key] for move in one["moves"] for key in ("date", "to_date")]
    return [_date(day) for day in dates]


def _fits(data, *days):
    """Whether these days can be added: in 2000 to 2099 and at most 1000 days from every other date."""
    dates = [*_all_dates(data), *days]
    return (max(dates) - min(dates)).days <= 1000 and min(dates).year >= 2000 and max(dates).year <= 2099


# Kind 3. "same bookings" puts together changes that leave every booking and its turn as they are, a shift, new names and
# rooms of their own. So the old entries stay the same, with the new names and days.
def _same(data, rng):
    changed = _copy(data)
    _same_turns(changed, rng)
    for one in changed["series"]:
        _later_first(changed, one, rng)
        _without_effect(changed, one, rng)
    _rename(changed)
    _new_rooms(changed, rng)
    _shift(changed, rng)
    # Kind 3, a new order: "closed, skip and weekdays are in no particular order"; moves and rooms are looked up by date and name.
    rng.shuffle(changed["closed"])
    rng.shuffle(changed["rooms"])
    for one in changed["series"]:
        for key in ("skip", "weekdays", "moves"):
            rng.shuffle(one[key])
    return changed


# Kind 3, no effect. "Days before `first` are not dates of the series": `first` can go on to any day up to the next date. If
# it was a date itself, `times` is one less, and its booking must be one that did not take place.
def _later_first(data, one, rng):
    first = _date(one["first"])
    is_date = _day_fits(one, first)
    unseen = one["first"] in one["skip"] or (
        one["first"] not in {move["date"] for move in one["moves"]}
        and (not data["from"] <= one["first"] <= data["to"] or one["first"] in data["closed"]))
    if is_date and (not unseen or one["times"] == 1):
        return
    if one["repeat"] == "weekly":
        monday = first - first.weekday() * DAY
        later = [n for n in one["weekdays"] if n > first.isoweekday()]
        if later:
            choices = [first + DAY, monday + (min(later) - 1) * DAY]
        else:
            monday += 7 * one["every"] * DAY
            choices = [monday, monday + (min(one["weekdays"]) - 1) * DAY]
        new = rng.choice(choices)
    else:
        new, month = None, first.month - 1
        while new is None:
            month += one["every"]
            if first.year + month // 12 > 2099:
                return
            try:
                new = date(first.year + month // 12, month % 12 + 1, first.day)
            except ValueError:
                pass  # "In a month that has no such day, the series has no date."
    if _fits(data, new):
        one["first"] = new.isoformat()
        if is_date and one["times"] is not None:
            one["times"] -= 1


# Kind 3, no effect. "Entries in `skip` and `moves` for days that are not dates of the series have no effect", and "a date
# that is in `skip` and in `moves` is skipped".
def _without_effect(data, one, rng):
    first = _date(one["first"])
    begin, end = _date(data["from"]), _date(data["to"])
    period = [begin + i * DAY for i in range((end - begin).days + 1)]
    others = [first - 7 * DAY, first - DAY]  # before `first`
    if one["stop"]:  # on or after `stop`
        stop = _date(one["stop"])
        others += [day for day in (stop + i * DAY for i in range(7)) if _day_fits(one, day)]
    others += rng.sample([day for day in period if not _day_fits(one, day)] or [first - DAY], 1)
    others += [day for day in (_date(move["to_date"]) for move in one["moves"][:2]) if not _day_fits(one, day)]
    if one["every"] > 1:  # in a week or month between two of the series
        if one["repeat"] == "weekly":
            monday = first + (7 - first.weekday()) * DAY
            others += [monday + (n - 1) * DAY for n in one["weekdays"]]
        else:
            others += [first + i * DAY for i in range(28, 32) if (first + i * DAY).day == first.day]
    moved = {move["date"] for move in one["moves"]}
    others = [day.isoformat() for day in dict.fromkeys(others) if _fits(data, day)]
    fitting = [day for day in others if _fits(data, _date(min(others)), _date(max(others)))]
    others = fitting or others[:1]
    rng.shuffle(others)
    for day in others[:2]:
        if len(one["moves"]) < 20 and day not in moved:
            one["moves"].append({"date": day, "to_date": rng.choice(period).isoformat(), "to_start": one["start"]})
    for day in others[2:4]:
        if len(one["skip"]) < 20 and day not in one["skip"]:
            one["skip"].append(day)
    for day in one["skip"][:2]:
        if len(one["moves"]) < 20 and day not in {move["date"] for move in one["moves"]}:
            one["moves"].append({"date": day, "to_date": rng.choice(period).isoformat(), "to_start": one["start"]})


# Kind 3, no effect. "Bookings with a higher priority number first; with equal priority, bookings that were not moved first;
# then by the place of their series." So of series with equal priority, the first can get a higher one if it has no moves.
# Only the order of priorities counts, and the place only for equal ones. Rooms don't touch each other.
def _same_turns(data, rng):
    for room in data["rooms"]:
        here = [one for one in data["series"] if one["room"] == room["name"]]
        groups = [[one for one in here if one["priority"] == p] for p in sorted({one["priority"] for one in here})[::-1]]
        while len(groups) < 9:
            able = [i for i, group in enumerate(groups) if len(group) > 1 and not group[0]["moves"]]
            if not able:
                break
            i = rng.choice(able)
            groups[i:i + 1] = [groups[i][:1], groups[i][1:]]
        _give_priorities(groups, 9, rng)
    queues = {}
    for one in data["series"]:
        queues.setdefault((one["room"], one["priority"]), []).append(one)
    places = [key for key, queue in queues.items() for _ in queue]
    rng.shuffle(places)
    data["series"] = [queues[key].pop(0) for key in places]


def _give_priorities(groups, highest, rng):
    for group, priority in zip(groups, sorted(rng.sample(range(1, highest + 1), len(groups)))[::-1]):
        for one in group:
            one["priority"] = priority


# Kind 3, new names. Ids only name a series. Names of rooms also order entries with the same date and start.
def _rename(data):
    for room in data["rooms"]:
        room["name"] = _new_name(room["name"])
    for one in data["series"]:
        one["id"], one["room"] = _new_name(one["id"]), _new_name(one["room"])


def _new_name(name):
    return "".join(chr(ord("a") + ord("z") - ord(letter)) for letter in name)


# Kind 3, a shift. Without monthly series, all days can go on or back by whole weeks.
def _shift(data, rng):
    if any(one["repeat"] == "monthly" for one in data["series"]):
        return
    dates = _all_dates(data)
    low = -((min(dates) - date(2000, 1, 1)).days // 7)
    high = (date(2099, 12, 31) - max(dates)).days // 7
    by = 7 * rng.randint(max(low, -60), min(high, 60)) * DAY

    def moved(day):
        return (_date(day) + by).isoformat()

    data["from"], data["to"], data["closed"] = moved(data["from"]), moved(data["to"]), [*map(moved, data["closed"])]
    for one in data["series"]:
        one["first"], one["skip"] = moved(one["first"]), [*map(moved, one["skip"])]
        one["stop"] = one["stop"] and moved(one["stop"])
        for move in one["moves"]:
            move["date"], move["to_date"] = moved(move["date"]), moved(move["to_date"])


# Kind 3, items added whose whole effect the spec states directly. A new room with new series doesn't touch the other rooms.
# Its series have one date each, or two, all on one open day. In the four rooms:
#   several: "If it clashed with several bookings that were granted before it, the one that starts earliest is named."
#   inplace: "bookings that were not moved before bookings that were moved", "even if its day and start stay the same".
#   crossed: "within one series, by series date, earliest first. For a moved booking this is the `date` it was moved from."
#   places:  of two moved bookings with equal priority, the "place of their series" goes before the series date.
def _new_rooms(data, rng):
    begin, end = _date(data["from"]), _date(data["to"])
    free = [day for day in (begin + i * DAY for i in range((end - begin).days + 1)) if day.isoformat() not in data["closed"]]
    if not free:
        return
    kinds = ["several", "inplace", "crossed", "places"]
    rng.shuffle(kinds)
    for kind in kinds[:3]:
        day = rng.choice(free)
        wanted = {"several": 3, "inplace": 2, "crossed": 1, "places": 2}[kind]
        if len(data["rooms"]) == 10 or len(data["series"]) + wanted > 20 or not _fits(data, day, day + 2 * DAY):
            continue
        used = {one["id"] for one in data["series"]}
        ids = rng.sample([a + b for a in "bmy" for b in "acgkotx" if a + b not in used], wanted)
        room = next(name for name in (kind + end for end in ("", "x", "y", "z", "xx", "xy", "xz", "yx", "yy", "yz", "zz"))
                    if name not in {r["name"] for r in data["rooms"]})
        data["rooms"].append({"name": room, "gap": rng.randint(0, 20)})

        def series(name, start, minutes, priority=5, days=(day,), moves=()):
            return {"id": name, "room": room, "priority": priority, "first": days[0].isoformat(), "repeat": "weekly",
                    "every": 1, "weekdays": [d.isoweekday() for d in days], "times": len(days), "stop": None,
                    "start": start, "minutes": minutes, "skip": [],
                    "moves": [{"date": old.isoformat(), "to_date": day.isoformat(), "to_start": at} for old, at in moves]}

        if kind == "several":
            two = [series(ids[0], "10:00", 30, rng.randint(4, 6)), series(ids[1], "12:00", 40, rng.randint(4, 6))]
            rng.shuffle(two)
            new = [*two, series(ids[2], "09:30", 240, 2)]
        elif kind == "inplace":
            new = [series(ids[0], "10:00", 60, moves=[(day, "10:00")]), series(ids[1], "10:30", 60)]
        elif kind == "crossed":
            new = [series(ids[0], "15:00", 60, days=(day, day + DAY), moves=[(day, "10:30"), (day + DAY, "10:00")])]
        else:
            new = [series(ids[0], "15:00", 60, days=(day + DAY,), moves=[(day + DAY, "10:30")]),
                   series(ids[1], "15:00", 60, moves=[(day, "10:00")])]
        spots = sorted(rng.randint(0, len(data["series"])) for _ in new)
        for i, (spot, one) in enumerate(zip(spots, new)):
            data["series"].insert(spot + i, one)


def _new_entries(kind, ids, day, room):
    rows = {"several": [("09:30", 2, 0), ("10:00", 0, None), ("12:00", 1, None)],
            "inplace": [("10:00", 0, 1), ("10:30", 1, None)],
            "crossed": [("10:00", 0, 0), ("10:30", 0, None)],
            "places": [("10:00", 1, 0), ("10:30", 0, None)]}[kind]
    return [{"date": day, "start": start, "room": room, "series": ids[one], "granted": by is None,
             "blocked_by": None if by is None else ids[by]} for start, one, by in rows]


def _compare_same(data, output, changed, changed_output):
    by = _date(changed["from"]) - _date(data["from"])
    old = {_new_name(room["name"]) for room in data["rooms"]}
    expected = [{**entry, "date": (_date(entry["date"]) + by).isoformat(), "room": _new_name(entry["room"]),
                 "series": _new_name(entry["series"]), "blocked_by": entry["blocked_by"] and _new_name(entry["blocked_by"])}
                for entry in output]
    expected.sort(key=lambda entry: (entry["date"], entry["start"], entry["room"]))
    if reason := _differ(expected, [entry for entry in changed_output if entry["room"] in old]):
        return reason
    for room in changed["rooms"]:
        if room["name"] in old:
            continue
        kind = next(k for k in ("several", "inplace", "crossed", "places") if room["name"].startswith(k))
        new = [one for one in changed["series"] if one["room"] == room["name"]]
        if kind == "several":
            new.sort(key=lambda one: (one["priority"] == 2, one["start"]))
        day = new[0]["moves"][0]["to_date"] if new[0]["moves"] else new[0]["first"]
        there = [entry for entry in changed_output if entry["room"] == room["name"]]
        if reason := _differ(_new_entries(kind, [one["id"] for one in new], day, room["name"]), there):
            return f"in the added room {room['name']}, {reason}"
    return None


def _differ(expected, found):
    for one, two in zip(expected, found):
        if one != two:
            return f"expected {one}, got {two}"
    if len(expected) != len(found):
        return f"expected {len(expected)} entries, got {len(found)}"
    return None


# Kind 3. "other dates" changes the dates of some series, each in one of these ways. The bookings of the other series stay.
#   skip:  a day is added to `skip`. If it had a booking, that one goes. "Skipped dates remain dates and are among the times."
#   move:  a move is added. If the day had a booking, it is held at the new day and start; dropped if that is closed or
#          outside. "The new day doesn't have to be before `stop`, and moving doesn't change the dates of the series."
#   stop:  an earlier `stop`. "Only days before `stop` are dates": the bookings from that day on go, the others stay.
#   times: a smaller `times`, where every date has its booking in the output: the earliest ones stay.
#   phase: `first` goes on by one week or month where `every` is more than 1: no day is a date before and after the change.
def _other_dates(data, rng):
    changed = _copy(data)
    begin, end = _date(data["from"]), _date(data["to"])
    period = [begin + i * DAY for i in range((end - begin).days + 1)]
    for one in changed["series"]:
        if rng.random() < 0.2:
            continue
        ways = ["skip", "skip", "move", "move", "move"]
        ways += [] if one["moves"] else ["stop", "stop"]
        if not one["moves"] and not one["skip"] and one["first"] >= data["from"] and one["times"] != 1 \
                and not any(one["first"] <= day <= data["to"] for day in data["closed"]):
            ways += ["times"] * 9
        if one["every"] > 1:
            ways += ["phase"] * 2
        way = rng.choice(ways)
        taken = {*data["closed"], *one["skip"], *(m["date"] for m in one["moves"]), *(m["to_date"] for m in one["moves"])}
        likely = [day for day in period if _likely(one, day)]
        open_days = [day for day in likely if day.isoformat() not in taken]
        if way == "skip" and open_days:
            for day in {open_days[0], rng.choice(open_days)} if rng.random() < 0.5 else {rng.choice(open_days)}:
                if len(one["skip"]) < 20:
                    one["skip"].append(day.isoformat())
        elif way == "move" and open_days and len(one["moves"]) < 20:
            day = rng.choice([open_days[0], rng.choice(open_days)])
            to = rng.choice([day, end, rng.choice(period), rng.choice(period), rng.choice(likely), rng.choice(likely),
                             *[_date(old) for old in one["skip"][:2]]])
            start = rng.choice([one["start"], rng.choice(data["series"])["start"]])
            one["moves"].append({"date": day.isoformat(), "to_date": to.isoformat(), "to_start": start})
        elif way == "stop" and likely:
            stop = min(rng.choice(likely) + rng.choice([0, 1]) * DAY, end)
            if one["stop"] is None or stop.isoformat() < one["stop"]:
                one["stop"] = stop.isoformat()
        elif way == "times":
            most = len(likely) if one["times"] is None else min(len(likely), one["times"] - 1)
            one["times"] = rng.randint(1, min(max(most, 1), 200))
        elif way == "phase":
            first = _date(one["first"])
            later = [first + 7 * DAY] if one["repeat"] == "weekly" else [
                first + i * DAY for i in range(28, 32) if (first + i * DAY).day == first.day]
            if later and _fits(changed, later[0]):
                one["first"] = later[0].isoformat()
    return changed


def _likely(one, day):
    """Used only to choose days that are worth changing."""
    first = _date(one["first"])
    if day < first or (one["stop"] and day >= _date(one["stop"])) or not _day_fits(one, day):
        return False
    if one["repeat"] == "weekly":
        return ((day - first).days + first.weekday()) // 7 % one["every"] == 0
    return ((day.year - first.year) * 12 + day.month - first.month) % one["every"] == 0


def _compare_dates(data, output, changed, changed_output):
    series = {one["id"]: one for one in data["series"]}
    gone, added, loose = [], Counter(), set()
    for new in changed["series"]:
        old, name = series[new["id"]], new["id"]
        mine = [entry for entry in output if entry["series"] == name]
        if new["first"] != old["first"]:
            loose.add(name)
            before, after = ({entry["date"] for entry in entries if entry["series"] == name
                              and not _moves_to(one, entry["date"], entry["start"])}
                             for one, entries in ((old, output), (new, changed_output)))
            if both := before & after:
                return f"{name} has dates in the same places after its first week or month moved on by one: {min(both)}"
        elif new["stop"] != old["stop"]:
            gone += [entry for entry in mine if entry["date"] >= new["stop"]]
        elif new["times"] != old["times"]:
            gone += mine[new["times"]:]
        elif len(new["skip"]) > len(old["skip"]):
            gone += [entry for entry in mine if entry["date"] in new["skip"] and entry["date"] not in old["skip"]
                     and not _moves_to(old, entry["date"], entry["start"])]
        elif len(new["moves"]) > len(old["moves"]):
            move = new["moves"][-1]
            left = [entry for entry in mine if entry["date"] == move["date"]]
            gone += left
            if left and changed["from"] <= move["to_date"] <= changed["to"] and move["to_date"] not in changed["closed"]:
                added[move["to_date"], move["to_start"], left[0]["room"], name] += 1
    return _compare_places(output, changed_output, gone, added, loose)


# Kind 3. The bookings that must stay are there, and only those. Rooms don't touch each other, and a refused booking gets in
# nobody's way: in a room that lost none but refused bookings and got no new ones, all entries stay as they were.
def _compare_places(output, changed_output, gone, added, loose=()):
    lost = {id(entry) for entry in gone}
    stay = [entry for entry in output if id(entry) not in lost]
    expected = Counter(_place(entry) for entry in stay if entry["series"] not in loose) + added
    found = Counter(_place(entry) for entry in changed_output if entry["series"] not in loose)
    if missing := expected - found:
        return f"the booking {min(missing)} is missing"
    if extra := found - expected:
        return f"the booking {min(extra)} should not be there"
    other = {entry["room"] for entry in gone if entry["granted"]} | {place[2] for place in added}
    other |= {entry["room"] for entry in [*output, *changed_output] if entry["series"] in loose}
    if reason := _differ([e for e in stay if e["room"] not in other], [e for e in changed_output if e["room"] not in other]):
        return f"in a room that should stay as it was, {reason}"
    return None


def _place(entry):
    return entry["date"], entry["start"], entry["room"], entry["series"]


# Kind 3. "fewer days" makes the period shorter and closes more days. "Bookings whose day is closed or outside the period are
# dropped", and the dates of a series don't depend on either.
def _fewer_days(data, rng):
    changed = _copy(data)
    begin, end = _date(data["from"]), _date(data["to"])
    length = (end - begin).days
    moves = [(_date(m["date"]), _date(m["to_date"])) for one in data["series"] for m in one["moves"]]
    if length and rng.random() < 0.8:
        ends = [new for old, new in moves if begin <= new < old and new < end]
        end = rng.choice(ends) if ends and rng.random() < 0.6 else end - rng.randint(1, max(1, length // 3)) * DAY
        changed["to"] = end.isoformat()
    length = (end - begin).days
    if length and rng.random() < 0.7:
        starts = [new for old, new in moves if old < new <= end and new > begin]
        begin = rng.choice(starts) if starts and rng.random() < 0.5 else begin + rng.randint(1, max(1, length // 3)) * DAY
        changed["from"] = begin.isoformat()
    days = [begin + i * DAY for i in range((end - begin).days + 1)]
    likely = [day for day in days if any(_likely(one, day) for one in data["series"])]
    left = [old for old, new in moves if old in days and new != old]
    for _ in range(rng.randint(0, 2)):
        day = rng.choice(left if left and rng.random() < 0.4 else likely or days).isoformat()
        if len(changed["closed"]) < 50 and day not in changed["closed"]:
            changed["closed"].append(day)
    return changed


def _compare_days(data, output, changed, changed_output):
    gone = [entry for entry in output
            if not changed["from"] <= entry["date"] <= changed["to"] or entry["date"] in changed["closed"]]
    return _compare_places(output, changed_output, gone, Counter())


# Kind 3. "put ahead" gives one series the highest priority of its room; the order of the others stays. All bookings stay in
# their places. If all of the series were granted before, considering them earlier grants and refuses the same bookings.
# A booking of lower priority was after them already, so what blocked it is the same; others may now name this series.
def _put_ahead(data, rng):
    changed = _copy(data)
    able = []
    for one in changed["series"]:
        above = {other["priority"] for other in changed["series"] if other["room"] == one["room"] and other is not one}
        if above and max(above) >= one["priority"] and len(above) <= 8:
            able.append(one)
    if not able:
        return None
    one = rng.choice(able)
    others = [other for other in changed["series"] if other["room"] == one["room"] and other is not one]
    levels = sorted({other["priority"] for other in others})[::-1]
    _give_priorities([[other for other in others if other["priority"] == level] for level in levels], 8, rng)
    one["priority"] = 9
    return changed


def _compare_ahead(data, output, changed, changed_output):
    old = {one["id"]: one["priority"] for one in data["series"]}
    ahead = _put_first(data, changed)
    if Counter(map(_place, output)) != Counter(map(_place, changed_output)):
        return "the bookings themselves changed"
    if not all(entry["granted"] for entry in output if entry["series"] == ahead):
        return None
    before, after = Counter(), Counter()
    for entries, count in ((output, before), (changed_output, after)):
        count.update((*_place(entry), entry["granted"]) for entry in entries)
    if before != after:
        return f"other bookings are granted, though all of {ahead} were granted before: {min((before - after) or after)}"
    places = Counter(map(_place, output))
    blocked = {_place(entry): entry["blocked_by"] for entry in changed_output}
    for entry in output:
        now = blocked[_place(entry)]
        if places[_place(entry)] > 1 or now == entry["blocked_by"]:
            continue
        if now != ahead or old[entry["series"]] < old[ahead]:
            return f"blocked_by should not change to {now}: {entry}"
    return None


def _put_first(data, changed):
    """The id of the series that got ahead: alone at priority 9 in its room now, and not alone at the top before."""
    old = {one["id"]: one["priority"] for one in data["series"]}
    for one in changed["series"]:
        others = [other for other in changed["series"] if other["room"] == one["room"] and other is not one]
        if one["priority"] == 9 and all(other["priority"] < 9 for other in others) \
                and any(old[other["id"]] >= old[one["id"]] for other in others):
            return one["id"]
