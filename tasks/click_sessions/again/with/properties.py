"""Properties of a right answer. Each has its kind (1 fact, 2 total, 3 effect of a change) and the rule of the spec."""
from collections import Counter

LAST, LIMIT, MOST = 2_000_000_000, 1_000_000, 300
KEYS = {"user", "start", "end", "clicks", "source"}


# ---- one input and its output

def check(data, output):
    # Kind 1, "Output": exactly these keys, whole numbers, null only where the spec has it.
    if type(output) is not dict or output.keys() != {"sessions", "average", "left_out"}:
        return "the output needs exactly the keys sessions, average and left_out"
    sessions, average, left_out = output["sessions"], output["average"], output["left_out"]
    if type(sessions) is not list or type(left_out) is not int or type(average) not in (int, type(None)):
        return "sessions, average or left_out has the wrong type"
    for row in sessions:
        if type(row) is not dict or row.keys() != KEYS:
            return "a session needs exactly the keys " + ", ".join(sorted(KEYS))
        if type(row["user"]) is not str or type(row["source"]) not in (str, type(None)):
            return "user or source of a session has the wrong type"
        if any(type(row[key]) is not int for key in ("start", "end", "clicks")):
            return "start, end and clicks must be whole numbers"
    return _order(sessions) or _against_input(data, sessions) or _numbers(data, sessions, average, left_out)


def _order(sessions):
    # Kind 1, "Output": sorted by start, then by user.
    places = [(row["start"], row["user"]) for row in sessions]
    if places != sorted(places):
        return "the sessions are not sorted by start and user"
    # Kind 1, "Sessions": a session of a user begins only when the one before is over.
    ends = {}
    for row in sessions:
        if row["start"] < ends.get(row["user"], 0):
            return f"two sessions of {row['user']} overlap"
        ends[row["user"]] = row["end"]
    return None


def _against_input(data, sessions):
    possible = {user: _possible(data, user) for user in _users(data)}
    for row in sessions:
        # Kind 1, "Users": every session is that of a user who occurs in the input.
        if row["user"] not in possible:
            return f"no user {row['user']} in the input"
        start, end = row["start"], row["end"]
        # Kind 1, "Sessions": bounds of a session's length.
        if not 0 <= end - start <= data["max_length"]:
            return f"a session from {start} to {end} is too long or ends before it starts"
        inside = [event for event in possible[row["user"]] if start <= event["time"] <= end]
        clicks = [event for event in inside if event["type"] == "click"]
        # Kind 1, "Sessions": it starts at a click, and ends at a click or a leave.
        if all(event["time"] != start for event in clicks):
            return f"no click of {row['user']} at the start {start}"
        if all(event["time"] != end or event["type"] == "ping" for event in inside):
            return f"no click or leave of {row['user']} at the end {end}"
        # Kind 1, "Sessions": with one click, only a leave can make the end later than the start.
        if row["clicks"] == 1 and end > start and all(e["time"] != end or e["type"] != "leave" for e in inside):
            return f"a session with one click ends at {end}, without a leave"
        # Kind 1, "Output": bounds of the number of clicks.
        if not 1 <= row["clicks"] <= len(clicks):
            return f"{row['clicks']} clicks in a session from {start} to {end}"
        # Kind 1, "Sessions": the source is one that a click in that time has.
        if row["source"] is not None and all(event["source"] != row["source"] for event in clicks):
            return f"no click with the source {row['source']} from {start} to {end}"
    # Kind 1, "Sessions": who clicked while signed in has a session.
    clicked = {event["user"] for event in data["events"] if event["type"] == "click"} - {None}
    if missing := clicked - {row["user"] for row in sessions}:
        return f"no session for {min(missing)}"
    return None


def _numbers(data, sessions, average, left_out):
    # Kind 2, "Users" and "Output": no event is both left out and a click of a session, and none is counted twice.
    if sum(row["clicks"] for row in sessions) + left_out > len(data["events"]):
        return "more clicks and left out events than events"
    # Kind 1, "Users": bounds. Only events without a user are left out, and surely those on a device nobody uses.
    used = {event["device"] for event in data["events"] if event["user"] is not None}
    nobody = [event["device"] for event in data["events"] if event["user"] is None]
    if not sum(device not in used for device in nobody) <= left_out <= len(nobody):
        return f"left_out can't be {left_out}"
    lengths = [row["end"] - row["start"] for row in sessions if row["clicks"] >= 2]
    # Kind 1, "Output": there is a number only if a session has two clicks.
    if average is not None and not lengths:
        return "an average without a session of two clicks"
    # Kind 1, "Output": null only if no session has two clicks.
    if average is None and lengths:
        return "no average, though a session has two clicks"
    # Kind 1, "Average length": bounds, the shortest and the longest of the lengths.
    if lengths and not min(lengths) <= average <= max(lengths):
        return f"the average {average} is not between the shortest and the longest length"
    return None


# ---- changed inputs

def changes(data, rng):
    made = [_retold(data, rng), _noise(data, rng), _added("callers", data, rng), _added("guests", data, rng),
            _scaled(data, rng)]
    return [change for change in made if change]


def compare(name, data, output, changed, changed_output):
    kind, *details = name.split()
    if kind == "noise":
        # Kind 3, the rules named in _noise: the added events have no effect.
        return None if changed_output == output else "events that count for nothing change the answer"
    if kind in ("callers", "guests"):
        return _compare_added(kind, details, data, output, changed_output)
    return _compare_times(kind, *map(int, details), data, output, changed_output)


def _factor(data, wanted, spare):
    """The largest factor up to `wanted` for which times and limits stay allowed, with `spare` seconds to add."""
    times = [event["time"] for event in data["events"]] or [0]
    limit = max(data["idle"], data["max_length"], data["repeat"]) + 1
    return max(1, min(wanted, LIMIT // limit, (LAST - spare) // (max(times) - min(times) + 1)))


def _retold(data, rng):
    """The same events, listed, timed and signed differently. Name: factor, new begin, most events at one time."""
    # Kind 3, "Users": the users are given or left away where the spec names the same user either way.
    events = _signed_differently([dict(event) for event in data["events"]], rng)
    # Kind 3, "Input": events of the same time count in the order listed, so later times in that order change nothing.
    # The times are multiplied to make room. The limits are multiplied too, up to the last value that divides the same.
    ties = max(Counter(event["time"] for event in events).values(), default=1)
    factor = _factor(data, max(10, 2 * ties), ties)
    if factor < 2 * ties:
        factor, ties = 1, 1
    old = min((event["time"] for event in events), default=0)
    longest = factor * (max((event["time"] for event in events), default=0) - old) + ties - 1
    begin = rng.randint(0, min(LAST - longest, 1_000_000_000))
    seen = Counter()
    for event in events:
        time = event["time"]
        event["time"] = begin + factor * (time - old) + (seen[time] if factor > 1 else 0)
        seen[time] += 1
    # Kind 3, "Input": the events are in no particular order.
    changed = {
        "events": _relisted(events, rng),
        "idle": factor * (data["idle"] - 1) + ties,
        "max_length": factor * (data["max_length"] + 1) - ties,
        "repeat": factor * (data["repeat"] + 1) - ties,
    }
    return f"retold {factor} {begin} {ties}", changed


def _signed_differently(events, rng):
    # An event without a user belongs to that of the next event on the device: it may as well carry that user.
    for event, _, after in _neighbours(events):
        if event["user"] is None and after and after["user"] is not None and rng.random() < 0.4:
            event["user"] = after["user"]
    # And one that carries the user of the next event on the device that has one may as well carry none.
    following = {}
    for event in reversed(sorted(events, key=lambda event: event["time"])):
        user, device = event["user"], event["device"]
        if user is not None:
            if following.get(device) == user and rng.random() < 0.6:
                event["user"] = None
            following[device] = user
    # All events of a user are taken together, whatever the device. No event without a user waits for the ones moved.
    movable = [event for event, before, _ in _neighbours(events)
               if event["user"] is not None and (before is None or before["user"] is not None)]
    devices = _fresh({event["device"] for event in events}, 2, "moved")
    for event in movable:
        if rng.random() < 0.6:
            event["device"] = rng.choice(devices)
    return events


def _neighbours(events):
    """[(event, the one before it on its device, the one after it)], fixed before anything is changed."""
    rows, last = [], {}
    for event in sorted(events, key=lambda event: event["time"]):
        row = [event, None, None]
        if before := last.get(event["device"]):
            row[1], before[2] = dict(before[0]), dict(event)
        last[event["device"]] = row
        rows.append(row)
    return rows


def _relisted(events, rng):
    times = [event["time"] for event in events]
    rng.shuffle(times)
    waiting = {}
    for event in events:
        waiting.setdefault(event["time"], []).append(event)
    queues = {time: iter(group) for time, group in waiting.items()}
    return [next(queues[time]) for time in times]


def _scaled(data, rng):
    """All times and limits multiplied. Name: factor, new begin, 1."""
    # Kind 3, "Sessions" and "Average length": the rules only compare times with each other and with the limits.
    factor = _factor(data, 1000, 0) // 2 * 2
    if factor < 2 or not data["events"]:
        return None
    old = min(event["time"] for event in data["events"])
    events = [{**event, "time": factor * (event["time"] - old)} for event in data["events"]]
    limits = {key: factor * data[key] for key in ("idle", "max_length", "repeat")}
    return f"scaled {factor} 0 1", {"events": events, **limits}


def _compare_times(kind, factor, begin, ties, data, output, changed_output):
    old = min((event["time"] for event in data["events"]), default=0)

    def by_user(sessions, time):
        rows = {}
        for row in sessions:
            rows.setdefault(row["user"], []).append((time(row["start"]), time(row["end"]), row["clicks"], row["source"]))
        return rows

    # Kind 3, the rules named in _retold and _scaled: the same sessions, at the new times.
    before = by_user(output["sessions"], lambda time: time)
    after = by_user(changed_output["sessions"], lambda time: (time - begin) // factor + old)
    if before != after:
        return f"{kind}: not the same sessions"
    if output["left_out"] != changed_output["left_out"]:
        return f"{kind}: left_out changes"
    # Kind 3, "Average length": it is multiplied like the times, but for the rounding.
    first, second = output["average"], changed_output["average"]
    if first is None or second is None:
        return None if first is second else f"{kind}: average is null for only one of the two"
    if factor == 1:
        return None if first == second else f"{kind}: the average changes"
    if kind == "retold":
        return None if abs(second - factor * first) <= factor / 2 + ties else f"{kind}: the average doesn't fit"
    low, middle, high = factor * (2 * first - 1), 2 * second, factor * (2 * first + 1)
    # Kind 3, "Average length", a half is rounded up. With a factor above the number of sessions, a half stays exact.
    exact = factor > len(output["sessions"])
    if not low <= middle <= high or exact and middle == high:
        return f"{kind}: the average {first} becomes {second}, with times {factor} as long"
    return None


def _noise(data, rng):
    """Adds events that have no effect, all on a device of their own."""
    device = _fresh({event["device"] for event in data["events"]}, 1, "noise")[0]
    room = min(MOST - len(data["events"]), 40)
    places = {id(event): i for i, event in enumerate(data["events"])}
    added = {}  # {place of an event: new ones listed right after it}

    def add(anchor, user, kind, time, page=None, source=None):
        nonlocal room
        if room > 0 and 0 <= time <= LAST:
            room -= 1
            added.setdefault(places[id(anchor)], []).append(
                {"time": time, "device": device, "user": user, "type": kind, "page": page, "source": source})

    for user in rng.sample(users := _users(data), len(users)):
        events = _possible(data, user)
        # Kind 3, "Sessions": a ping or leave when no session is open is ignored, here before the user's first event.
        if rng.random() < 0.5:
            add(events[0], user, rng.choice(["ping", "leave"]), events[0]["time"] - 1)
        for i, event in enumerate(events):
            time = event["time"]
            to_next = events[i + 1]["time"] - time if i + 1 < len(events) else LAST
            to_click = next((later["time"] - time for later in events[i + 1:] if later["type"] == "click"), LAST)
            # Kind 3, "Sessions": what comes `idle` seconds after all earlier events of the user finds no open session.
            if to_next > data["idle"] and rng.random() < 0.6:
                add(event, user, rng.choice(["leave", "leave", "ping"]), time + data["idle"])
            if event["user"] != user:
                continue
            # Kind 3, "Sessions": after a leave, pings and leaves are ignored until the next click.
            if event["type"] == "leave" and rng.random() < 0.7:
                gap = max(0, min(to_click - 1, rng.choice([0, 1, data["idle"] - 1])))
                add(event, user, rng.choice(["ping", "leave"]), time + gap)
            # Kind 3, "Repeated clicks": a click on the page of the last one kept, at most `repeat` seconds later, plays
            # no part. A click on another page than the one before is kept; one at the same time as `event` always goes.
            if event["type"] == "click" and rng.random() < 0.8:
                kept = _surely_kept(events[:i], event)
                gap = max(0, min(to_click - 1, data["repeat"])) if kept else 0
                add(event, user, "click", time + gap, event["page"], rng.choice([None, "noise-1", "noise-2"]))
    if not added:
        return None
    events = []
    for i, event in enumerate(data["events"]):
        events += [dict(event), *added.get(i, [])]
    return "noise", {**data, "events": events}


def _surely_kept(earlier, click):
    """Is the user's click before this one surely on another page? `earlier` may hold clicks of others."""
    for event in reversed(earlier):
        if event["type"] == "click":
            if event["page"] == click["page"]:
                return False
            if event["user"] is not None:
                return True
    return True


# ---- added users

def _callers(data, time, names):
    """New users with one click per session: (events, their sessions, how many events belong to nobody)."""
    idle, step = data["idle"], min(data["idle"] - 1, data["max_length"])
    a, b, c, d, e = names
    return [
        # Kind 3, "Sessions": a session ends at its leave.
        _click(time, a, "p1"), _sign(time + step, a, "leave"),
        # Kind 3, "Sessions": pings don't move the end.
        _click(time, b, "p1", "s1"), _sign(time + step, b, "ping"),
        # Kind 3, "Sessions": a leave `idle` seconds later doesn't belong to the session.
        _click(time, c, "p1"), _sign(time + idle, c, "leave"),
        # Kind 3, "Sessions": a ping or leave when no session is open is ignored.
        _sign(time, d, "ping"), _sign(time, d, "leave"), _click(time, d, "p1", "s2"),
        # Kind 3, "Users": without a user, an event belongs to the next user on the device, or else to nobody.
        {**_click(time, e, "p1", "s1"), "user": None}, _sign(time + step, e, "ping"),
        {**_click(time + step, e, "p2"), "user": None},
    ], [_row(a, time, time + step, 1), _row(b, time, time, 1, "s1"), _row(c, time, time, 1), _row(d, time, time, 1, "s2"),
        _row(e, time, time, 1, "s1")], 1


def _guests(data, time, names):
    """New users with several clicks: (events, their sessions, how many events belong to nobody)."""
    longest, step = data["max_length"], min(data["idle"] - 1, data["max_length"] // 2)
    a, b, c, d, e = names
    events = [
        # Kind 3, "Sessions": pings keep a session from going idle.
        _click(time, a, "p1"), _sign(time + step, a, "ping"), _click(time + 2 * step, a, "p2", "s1"),
        # Kind 3, "Repeated clicks": only the last click kept counts, so a click on another page lies between these.
        _click(time, b, "p1"), _click(time, b, "p2"), _click(time, b, "p1"),
        # Kind 3, "Sessions": the first source is that of the session, and a click with a different one ends it.
        _click(time, c, "p1"), _click(time, c, "p2", "s1"), _click(time, c, "p3"), _click(time, c, "p4", "s1"),
        _click(time, c, "p5", "s2"), _click(time, c, "p6"),
        # Kind 3, "Sessions": a click after a leave begins a new session, which has no source yet.
        _click(time, d, "p1", "s1"), _click(time, d, "p2"), _sign(time, d, "leave"), _click(time, d, "p3"),
        _click(time, d, "p4", "s2"), _click(time, d, "p5"),
    ]
    rows = [_row(a, time, time + 2 * step, 2, "s1"), _row(b, time, time, 3), _row(c, time, time, 4, "s1"),
            _row(c, time, time, 2, "s2"), _row(d, time, time, 2, "s1"),
            _row(d, time, time, 3, "s2")]
    # Kind 3, "Sessions": a click `max_length` seconds after the first belongs to the session, one a second later doesn't.
    # The two pings between them are less than `idle` seconds from each other and from the clicks.
    if 3 * (data["idle"] - 1) >= longest:
        events += [_click(time, e, "p1"), _sign(time + longest // 3, e, "ping"), _sign(time + 2 * longest // 3, e, "ping"),
                   _click(time + longest, e, "p2"), _click(time + longest + 1, e, "p3")]
        rows += [_row(e, time, time + longest, 2), _row(e, time + longest + 1, time + longest + 1, 1)]
    return events, rows, 0


GROUPS = {"callers": _callers, "guests": _guests}


def _added(kind, data, rng):
    """Name: the time at which the new users come, and their names."""
    reach = max(data["idle"], data["max_length"]) + 1
    times = [event["time"] for event in data["events"] if event["time"] + reach <= LAST] or [LAST - reach]
    time = rng.choice(times)
    taken = {*_users(data), *(event["device"] for event in data["events"])}
    names = _fresh(taken, 5, rng.choice(["a", "m-", "z/", "0"]))
    rng.shuffle(names)
    events = GROUPS[kind](data, time, names)[0]
    if len(events) + len(data["events"]) > MOST:
        return None
    return f"{kind} {time} {' '.join(names)}", {**data, "events": [*map(dict, data["events"]), *events]}


def _compare_added(kind, details, data, output, changed_output):
    time, *names = details
    _, rows, nobody = GROUPS[kind](data, int(time), names)
    # Kind 3, "Users": users don't affect each other, so the other sessions stay as they are.
    if [row for row in changed_output["sessions"] if row["user"] not in names] != output["sessions"]:
        return f"{kind}: new users change the sessions of others"
    # Kind 3, the rules named in _callers and _guests: exactly the sessions of the new users are added.
    for name in names:
        if [row for row in changed_output["sessions"] if row["user"] == name] != [row for row in rows if row["user"] == name]:
            return f"{kind}: not the sessions that the new user {name} adds"
    if changed_output["left_out"] != output["left_out"] + nobody:
        return f"{kind}: left_out must grow by {nobody}"
    # Kind 3, "Average length": sessions with one click don't count; others draw the average towards their lengths.
    lengths = [row["end"] - row["start"] for row in rows if row["clicks"] >= 2]
    before, after = output["average"], changed_output["average"]
    if not lengths:
        return None if after == before else f"{kind}: sessions with one click change the average"
    known = lengths if before is None else [*lengths, before]
    if after is None or not min(known) <= after <= max(known):
        return f"{kind}: the average {after} is not between the one before and the new lengths"
    return None


def _click(time, user, page, source=None):
    return {"time": time, "device": user, "user": user, "type": "click", "page": page, "source": source}


def _sign(time, user, kind):
    return {"time": time, "device": user, "user": user, "type": kind, "page": None, "source": None}


def _row(user, start, end, clicks, source=None):
    return {"user": user, "start": start, "end": end, "clicks": clicks, "source": source}


# ---- helpers

def _users(data):
    return sorted({event["user"] for event in data["events"]} - {None})


def _possible(data, user):
    """In order, the events of a user and those without one on a device that the user occurs on."""
    devices = {event["device"] for event in data["events"] if event["user"] == user}
    events = [event for event in data["events"]
              if event["user"] == user or event["user"] is None and event["device"] in devices]
    return sorted(events, key=lambda event: event["time"])


def _fresh(taken, count, prefix):
    """`count` names that aren't taken."""
    names = (f"{prefix}{n}" for n in range(1, 2000))
    return [name for name, _ in zip((name for name in names if name not in taken), range(count))]
