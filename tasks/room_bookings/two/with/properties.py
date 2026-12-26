"""Properties of a right answer for room_bookings. Each comment gives the kind (1, 2 or 3) and the rule of the spec."""
import copy
from collections import Counter
from datetime import date, timedelta

KEYS = {"date", "start", "room", "series", "granted", "blocked_by"}
DAY = timedelta(days=1)


# ---------------------------------------------------------------- facts about one output

def check(data, output):
    # Kind 1, "Output": a list of objects with exactly the keys shown, of the types shown.
    if type(output) is not list:
        return "the output is not a list"
    series = {s["id"]: (place, s) for place, s in enumerate(data["series"])}
    for i, row in enumerate(output):
        if type(row) is not dict or set(row) != KEYS:
            return f"entry {i}: not an object with the right keys"
        if any(type(row[key]) is not str for key in ("date", "start", "room", "series")):
            return f"entry {i}: date, start, room and series must be strings"
        if type(row["granted"]) is not bool:
            return f"entry {i}: granted must be a boolean"
        # Kind 1, "Output": blocked_by is null for a granted booking and the id of a series for a refused one.
        if (row["blocked_by"] is None) != row["granted"]:
            return f"entry {i}: blocked_by doesn't fit granted"
        # Kind 1, "Output": the names occur in the input, and a booking is in the room of its series.
        if row["series"] not in series or (not row["granted"] and row["blocked_by"] not in series):
            return f"entry {i}: unknown series"
        if row["room"] != series[row["series"]][1]["room"]:
            return f"entry {i}: not the room of its series"
        # Kind 1, "Bookings that take place": no day that is closed or outside the period.
        if not data["from"] <= row["date"] <= data["to"] or row["date"] in data["closed"]:
            return f"entry {i}: the day is closed or outside the period"

    # Kind 1, "Output": ordered by date, start and room.
    keys = [(row["date"], row["start"], row["room"]) for row in output]
    if keys != sorted(keys):
        return "the entries are not in order"

    # Kind 1, "Dates of a series" (`times`) and "one booking for each of its dates": a bound on the number of entries.
    for name, count in Counter(row["series"] for row in output).items():
        times = series[name][1]["times"]
        if times is not None and count > times:
            return f"{name} has more bookings than its times"

    # Kind 1, "Skipped and moved dates": an entry is at a place that a move names, or at the usual start on a day that
    # `first`, `stop`, `skip`, `weekdays` and the day of the month don't exclude.
    ranks = []
    for i, row in enumerate(output):
        place, own = series[row["series"]]
        found = _possible_ranks(place, own, row)
        if not found:
            return f"entry {i}: its series can't have a booking at this day and time"
        ranks.append(found)

    # Kind 1, "Output": entries equal in date, start and room are in the order in which they were considered.
    for i in range(1, len(output)):
        if keys[i - 1] == keys[i] and min(ranks[i - 1]) > max(ranks[i]):
            return f"entry {i}: was considered before the equal entry in front of it"

    spans = [_span(series[row["series"]][1], row) for row in output]
    gaps = {room["name"]: room["gap"] for room in data["rooms"]}
    granted = {}
    for i, row in enumerate(output):
        if row["granted"]:
            granted.setdefault(row["room"], []).append(i)
    # Kind 1, "Who gets the room": no two granted bookings of a room clash.
    for room, places in granted.items():
        for n, i in enumerate(places):
            for j in places[n + 1:]:
                if _clash(spans[i], spans[j], gaps[room]):
                    return f"entries {i} and {j} are both granted but clash"
    # Kind 1, "Who gets the room" and "Output": the series named by a refused entry has a granted booking in that room
    # that clashes with it and can have been considered before it.
    for i, row in enumerate(output):
        if not row["granted"] and not any(
            output[j]["series"] == row["blocked_by"] and _clash(spans[i], spans[j], gaps[row["room"]])
            and min(ranks[j]) < max(ranks[i])
            for j in granted.get(row["room"], [])
        ):
            return f"entry {i}: {row['blocked_by']} has no granted booking that can have blocked it"
    return None


def _possible_ranks(place, series, row):
    """The places in the order of consideration that an entry can have, by which of the series' bookings it can be."""
    found = [(-series["priority"], 1, place, move["date"]) for move in series["moves"]
             if (move["to_date"], move["to_start"]) == (row["date"], row["start"])
             and move["date"] not in series["skip"] and _may_be_date(series, move["date"])]
    if (row["start"] == series["start"] and row["date"] not in series["skip"] and _may_be_date(series, row["date"])
            and all(move["date"] != row["date"] for move in series["moves"])):
        found.append((-series["priority"], 0, place, row["date"]))
    return found


def _may_be_date(series, day):
    """False if `first`, `stop`, the weekday or the day of the month alone rules the day out."""
    if day < series["first"] or (series["stop"] is not None and day >= series["stop"]):
        return False
    if series["repeat"] == "monthly":
        return day[8:] == series["first"][8:]
    return date.fromisoformat(day).isoweekday() in series["weekdays"]


def _span(series, row):
    begin = date.fromisoformat(row["date"]).toordinal() * 1440 + _minute(row["start"])
    return begin, begin + series["minutes"]


def _clash(one, other, gap):
    return one[0] < other[1] + gap and other[0] < one[1] + gap


def _minute(text):
    return int(text[:2]) * 60 + int(text[3:])


def _time(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    if not data["series"]:
        return []
    found = [("same bookings", _rewritten(data, rng))]
    added = _with_last_series(data, rng)
    if added:
        found.append(("series added", added))
    return found


def _limits(data):
    """The earliest and the latest day that a changed input may use."""
    days = [data["from"], data["to"], *data["closed"]]
    for series in data["series"]:
        days += [series["first"], *series["skip"], *([series["stop"]] if series["stop"] else [])]
        days += [move[key] for move in series["moves"] for key in ("date", "to_date")]
    low, high = date.fromisoformat(min(days)), date.fromisoformat(max(days))
    spare = (1000 - (high - low).days) // 2
    return (max(date(2000, 1, 1), low - timedelta(days=min(spare, (low - date(2000, 1, 1)).days))),
            min(date(2099, 12, 31), high + timedelta(days=min(spare, (date(2099, 12, 31) - high).days))))


def _open_days(data):
    first, last = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    days = [(first + i * DAY).isoformat() for i in range((last - first).days + 1)]
    return [day for day in days if day not in data["closed"]] or days


def _rewritten(data, rng):
    """The same bookings, written in another way."""
    new = copy.deepcopy(data)
    limits, open_days = _limits(data), _open_days(data)
    for series in new["series"]:
        _start_earlier(series, data["from"], limits[0], rng)
        if series["stop"] is not None and rng.random() < 0.8:
            _skip_from_stop(series, data["to"])
        _add_strays(series, data, open_days, limits, rng)

    # Kind 3, "Who gets the room": a clash depends on the minutes from one end to the next start compared with `gap`, so
    # minutes taken from the gap and given to every booking of the room change nothing.
    for room in new["rooms"]:
        inside = [series for series in new["series"] if series["room"] == room["name"]]
        if inside:
            lengths = [series["minutes"] for series in inside]
            low, high = -min(120 - room["gap"], min(lengths) - 1), min(room["gap"], 1440 - max(lengths))
            shift = rng.choice([low, high, rng.randint(low, high)])
            room["gap"] -= shift
            for series in inside:
                series["minutes"] += shift

    # Kind 3, a shift: with every time of day later by the same minutes and no day changed, only `start` shifts.
    clocks = [_minute(series["start"]) for series in new["series"]]
    clocks += [_minute(move["to_start"]) for series in new["series"] for move in series["moves"]]
    shift = rng.randint(-min(clocks), 1439 - max(clocks))
    for series in new["series"]:
        series["start"] = _time(_minute(series["start"]) + shift)
        for move in series["moves"]:
            move["to_start"] = _time(_minute(move["to_start"]) + shift)

    # Kind 3, "Who gets the room", 1: only which priority is higher counts.
    levels = sorted({series["priority"] for series in new["series"]})
    levels = dict(zip(levels, sorted(rng.sample(range(1, 10), len(levels)))))
    # Kind 3, "Input" and "Output": ids and names are only names. Rooms are listed by name, series by place.
    ids, rooms = _names(len(new["series"]), rng), _names(len(new["rooms"]), rng)
    rooms = {room["name"]: name for room, name in zip(new["rooms"], rooms)}
    for series, name in zip(new["series"], ids):
        series["id"], series["room"], series["priority"] = name, rooms[series["room"]], levels[series["priority"]]
        # Kind 3, a new order: these lists are in no particular order.
        for key in ("weekdays", "skip", "moves"):
            rng.shuffle(series[key])
    for room in new["rooms"]:
        room["name"] = rooms[room["name"]]
    rng.shuffle(new["rooms"])
    rng.shuffle(new["closed"])
    return new


def _names(count, rng):
    names = set()
    while len(names) < count:
        names.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 4))))
    names = sorted(names)
    rng.shuffle(names)
    return names


def _month_on(first, months):
    """The same day of the month some months on, or None if that month has no such day."""
    month = first.year * 12 + first.month - 1 + months
    try:
        return date(month // 12, month % 12 + 1, first.day)
    except ValueError:
        return None


def _start_earlier(series, begin, low, rng):
    # Kind 3, "Dates of a series" and "Skipped and moved dates": with `first` earlier in its calendar week, or whole
    # steps of `every` earlier, the later dates stay the same. The dates gained in front are skipped (or are before the
    # period and not moved), and `times` grows by their number because skipped dates are among the `times`.
    first = date.fromisoformat(series["first"])
    if series["repeat"] == "weekly":
        monday, step = first - first.weekday() * DAY, 7 * series["every"]
        back = rng.choice([0, 1, 1, 2])
        new_first = min(first, monday - back * step * DAY + rng.randint(0, 6) * DAY)
        gained = [monday + (weekday - 1 - i * step) * DAY for i in range(back + 1) for weekday in series["weekdays"]]
        gained = [day for day in gained if new_first <= day < first]
    else:
        gained, wanted = [], rng.choice([1, 1, 2])
        for i in range(1, 13):
            day = _month_on(first, -i * series["every"])
            if day and len(gained) < wanted:
                gained.append(day)
        new_first = min([first, *gained])
    gained = [day.isoformat() for day in gained]
    if rng.random() < 0.4:
        moved = {move["date"] for move in series["moves"]}
        hidden = [day for day in gained if day >= begin or day in moved]
    else:
        hidden = gained
    skip = sorted({*series["skip"], *hidden})
    if new_first < low or len(skip) > 20 or (series["times"] or 0) + len(gained) > 200:
        return
    series["first"], series["skip"] = new_first.isoformat(), skip
    if series["times"] is not None:
        series["times"] += len(gained)


def _skip_from_stop(series, end):
    # Kind 3, "Dates of a series" and "Skipped and moved dates": days from `stop` on have no booking, and neither have
    # skipped ones, so skipping every such day that could matter does the same as `stop`.
    last = date.fromisoformat(max([end, *(move["date"] for move in series["moves"])]))
    day, skip = date.fromisoformat(max(series["stop"], series["first"])), set(series["skip"])
    without = {**series, "stop": None}
    while day <= last and len(skip) <= 20:
        if _may_be_date(without, day.isoformat()):
            skip.add(day.isoformat())
        day += DAY
    if len(skip) <= 20:
        series["skip"], series["stop"] = sorted(skip), None


def _add_strays(series, data, open_days, limits, rng):
    # Kind 3, "Skipped and moved dates": entries in `skip` and `moves` for days that are not dates of the series have no
    # effect, and neither has a move of a skipped date.
    first, every = date.fromisoformat(series["first"]), series["every"]
    begin, end = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    near = [begin + rng.randint(-7, (end - begin).days + 7) * DAY for _ in range(4)]
    groups = [[day for day in near if not _may_be_date(series, day.isoformat())]]  # ruled out by one field alone
    if series["repeat"] == "weekly":
        groups.append([first - first.weekday() * DAY + (weekday - 1) * DAY for weekday in series["weekdays"]])
        groups[-1] = [day for day in groups[-1] if day < first]  # before `first`, in its week
        if every > 1:  # in a week between two weeks of the series
            week = first - first.weekday() * DAY
            between = [week + (7 * i + weekday - 1) * DAY for i in range(1, 60) if i % every
                       for weekday in series["weekdays"]]
            groups.append([day for day in between if begin - 7 * DAY <= day <= end] or between[:3])
    else:
        months = range(1, 1 + max(3, (end.year - first.year) * 12 + end.month - first.month))
        if every > 1:  # in a month between two months of the series
            groups.append([day for i in months if i % every and (day := _month_on(first, i))][-3:])
        short = [i for i in months if i % every == 0 and _month_on(first, i) is None]
        ends = []
        for i in short[-2:]:  # the last day of a month without such a day, and the days after it
            after = _month_on(first.replace(day=1), i + 1)
            ends += [after - DAY, after, after + DAY, after + 2 * DAY]
        groups.append([day for day in ends if day.day != first.day])
    if series["stop"] is not None:
        stop = date.fromisoformat(series["stop"])
        groups.append([stop, stop, stop + rng.randint(1, 7) * DAY])
    groups.append([date.fromisoformat(day) for day in series["skip"]])

    taken = {move["date"] for move in series["moves"]}
    targets = [move["to_date"] for move in series["moves"]]
    for days in groups:
        days = [day for day in days if limits[0] <= day <= limits[1] and day.isoformat() not in taken]
        if days and len(series["moves"]) < 20:
            day = rng.choice(days).isoformat()
            taken.add(day)
            clock = min(1439, max(0, _minute(series["start"]) + rng.choice([0, 0, -45, 30, 120])))
            series["moves"].append({"date": day, "to_date": rng.choice(open_days), "to_start": _time(clock)})
    for day in targets:
        if len(series["skip"]) < 20 and day not in series["skip"] and not _may_be_date(series, day):
            series["skip"].append(day)


def _with_last_series(data, rng):
    # Kind 3, an item added: a series whose bookings are all moved and are considered after all others. No priority is
    # lower, and with an equal one it is behind bookings that were not moved and behind earlier series with moves.
    if len(data["series"]) == 20:
        return None
    new, limits, open_days = copy.deepcopy(data), _limits(data), _open_days(data)
    lowest = min(series["priority"] for series in data["series"])
    place = max([i + 1 for i, series in enumerate(data["series"]) if series["priority"] == lowest and series["moves"]],
                default=0)

    begin, end = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    step = 7 * rng.choice([1, 1, 2, 3])
    first = begin - rng.randint(1, step) * DAY
    count = (end - first).days // step + 2
    stop = None
    if rng.random() < 0.5:
        count = rng.randint(min(3, count), count)
        stop = (first + ((count - 1) * step + 1) * DAY).isoformat()
    beyond = first + count * step * DAY
    if first < limits[0] or beyond > limits[1]:
        return None
    own = [(first + i * step * DAY).isoformat() for i in range(count)]
    skipped = rng.sample(own, 1) if count > 2 else []

    rooms = [series["room"] for series in data["series"]]
    room = max(sorted(set(rooms)), key=rooms.count) if rng.random() < 0.7 else rng.choice(data["rooms"])["name"]
    start = _time(rng.randint(0, 1439))
    targets = [data["to"], data["from"], *skipped, *(rng.sample(data["closed"], 1) if data["closed"] else [])]
    targets += [rng.choice(open_days) for _ in own]
    targets = targets[:count]
    rng.shuffle(targets)
    moves = [{"date": day, "to_date": target, "to_start": _time(rng.randint(0, 1439))}
             for day, target in zip(own, targets)]
    if count > 3 and rng.random() < 0.3:
        moves[1].update(to_date=moves[2]["to_date"], to_start=moves[2]["to_start"])
    if rng.random() < 0.3:
        move = rng.choice(moves)
        move.update(to_date=move["date"], to_start=start)
    # The first `times` moves are those of the dates of the new series, the rest are for other days.
    for day in (beyond, first + rng.randint(1, step - 1) * DAY):
        moves.append({"date": day.isoformat(), "to_date": rng.choice(open_days), "to_start": start})
    used = {series["id"] for series in data["series"]}
    new["series"].insert(place, {
        "id": next(name for name in _names(40, rng) if name not in used), "room": room, "priority": lowest,
        "first": own[0], "repeat": "weekly", "every": step // 7, "weekdays": [first.isoweekday()], "times": count,
        "stop": stop, "start": start, "minutes": rng.choice([1440, 1440, 700, 300, 30]), "skip": skipped, "moves": moves,
    })
    return new


# ---------------------------------------------------------------- the two outputs together

def compare(name, data, output, changed, changed_output):
    if name == "same bookings":
        return _compare_same(data, output, changed, changed_output)
    return _compare_added(data, output, changed, changed_output)


def _compare_same(data, output, changed, changed_output):
    # Kind 3: the rules named in _rewritten and its helpers. Only names and the shift of `start` differ.
    ids = {old["id"]: new["id"] for old, new in zip(data["series"], changed["series"])}
    rooms = {old["room"]: new["room"] for old, new in zip(data["series"], changed["series"])}
    shift = _minute(changed["series"][0]["start"]) - _minute(data["series"][0]["start"])
    wanted = [{
        "date": row["date"], "start": _time(_minute(row["start"]) + shift), "room": rooms[row["room"]],
        "series": ids[row["series"]], "granted": row["granted"], "blocked_by": ids.get(row["blocked_by"]),
    } for row in output]
    wanted.sort(key=lambda row: (row["date"], row["start"], row["room"]))
    if changed_output != wanted:
        return "the same bookings written in another way give another answer"
    return None


def _compare_added(data, output, changed, changed_output):
    old = {series["id"] for series in data["series"]}
    added = next(series for series in changed["series"] if series["id"] not in old)
    # Kind 3, "Who gets the room": bookings are considered one after the other, so those considered last have no effect on
    # the others.
    if [row for row in changed_output if row["series"] != added["id"]] != output:
        return "a series that is considered last changes the other bookings"
    # Kind 3, "Skipped and moved dates" and "Bookings that take place": a moved booking is held on `to_date` at
    # `to_start`, unless its date is skipped or the new day is closed or outside the period.
    rows = [row for row in changed_output if row["series"] == added["id"]]
    wanted = Counter((move["to_date"], move["to_start"]) for move in added["moves"][:added["times"]]
                     if move["date"] not in added["skip"] and move["to_date"] not in changed["closed"]
                     and changed["from"] <= move["to_date"] <= changed["to"])
    if Counter((row["date"], row["start"]) for row in rows) != wanted:
        return "the added series doesn't have the bookings its moves say"
    # Kind 3, "Output", blocked_by: an added booking that clashes with bookings granted before it is refused and names the
    # one that starts earliest.
    lengths = {series["id"]: series for series in changed["series"]}
    gap = next(room["gap"] for room in changed["rooms"] if room["name"] == added["room"])
    before = [(_span(lengths[row["series"]], row), row["series"]) for row in output
              if row["granted"] and row["room"] == added["room"]]
    own = [_span(added, row) for row in rows if row["granted"]]
    for row in rows:
        span = _span(added, row)
        clashes = [other for other in before if _clash(span, other[0], gap)]
        if not clashes:
            continue
        earliest = min(clashes)
        if row["granted"]:
            return "an added booking is granted against one granted before it"
        if row["blocked_by"] != earliest[1] and not (
            row["blocked_by"] == added["id"] and any(_clash(span, one, gap) and one < earliest[0] for one in own)
        ):
            return "an added booking doesn't name the earliest booking it clashed with"
    return None
