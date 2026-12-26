"""Properties for click_sessions. Each comment gives the kind from the brief (1, 2 or 3) and the rule of the spec."""
import json

LAST, LIMIT, MOST = 2_000_000_000, 1_000_000, 300


def _in_order(events):
    return sorted(events, key=lambda event: event["time"])


def _whole(value):
    return type(value) is int


# ---------------------------------------------------------------- one output

def check(data, output):
    return _shape(output) or _order(output) or _sessions(data, output) or _totals(data, output) or _average(output)


def _shape(output):
    # Kind 1. "Objects have exactly the keys shown. Numbers are integers."
    if type(output) is not dict or set(output) != {"sessions", "average", "left_out"}:
        return "the output needs exactly the keys sessions, average and left_out"
    if type(output["sessions"]) is not list:
        return "sessions must be a list"
    for row in output["sessions"]:
        if type(row) is not dict or set(row) != {"user", "start", "end", "clicks", "source"}:
            return "a session needs exactly the keys user, start, end, clicks and source"
        if not all(_whole(row[key]) for key in ("start", "end", "clicks")):
            return "start, end and clicks must be integers"
        if type(row["user"]) is not str or not (row["source"] is None or type(row["source"]) is str):
            return "user must be a string, source a string or null"
    if not (output["average"] is None or _whole(output["average"])) or not _whole(output["left_out"]):
        return "average must be an integer or null, left_out an integer"
    return None


def _order(output):
    # Kind 1. "sessions is sorted by start. Sessions with the same start are sorted by user"
    keys = [(row["start"], row["user"]) for row in output["sessions"]]
    return "sessions are not sorted by start and user" if keys != sorted(keys) else None


def _sessions(data, output):
    idle, longest = data["idle"], data["max_length"]
    last, near = {}, {}
    users = {event["user"] for event in data["events"]} - {None}
    for user in users:
        near[user] = _in_order(event for event in data["events"] if event["user"] in (user, None))
    for row in output["sessions"]:
        user, start, end = row["user"], row["start"], row["end"]
        where = f"session of {user} from {start} to {end}"
        # Kind 1. The user of a session is a user of the input.
        if user not in users:
            return f"{where}: no such user"
        # Kind 1. "It ends at its last click, or at its leave"; no session lasts longer than max_length.
        if not 0 <= end - start <= longest:
            return f"{where}: its length is not between 0 and max_length"
        inside = [event for event in near[user] if start <= event["time"] <= end]
        clicks = [event for event in inside if event["type"] == "click"]
        leaves = {event["time"] for event in inside if event["type"] == "leave"}
        # Kind 1. "A session starts at its first click."
        if not any(event["time"] == start for event in clicks):
            return f"{where}: no click at its start"
        # Kind 1. "It ends at its last click, or at its leave if it has one."
        if end not in leaves and not any(event["time"] == end for event in clicks):
            return f"{where}: no click or leave at its end"
        # Kind 1. A session begins with a click, and has no more clicks than the input has in that time.
        if not 1 <= row["clicks"] <= len(clicks):
            return f"{where}: impossible number of clicks"
        # Kind 1. "It ends at its last click, or at its leave": a single click is start and last click at once.
        if row["clicks"] == 1 and end > start and end not in leaves:
            return f"{where}: one click and no leave, but a length"
        # Kind 1. "The source of a session is the first source that any of its clicks has."
        if row["source"] is not None and all(event["source"] != row["source"] for event in clicks):
            return f"{where}: no click in that time has its source"
        # Kind 1. A session has ended before an event that comes idle seconds or more after its latest event.
        if any(b["time"] - a["time"] >= idle for a, b in zip(inside, inside[1:])):
            return f"{where}: goes on after a time without events of idle or more"
        # Kind 1. A session has ended before an event if it contains a leave.
        if any(event["type"] == "leave" and event["user"] == user and start < event["time"] < end for event in inside):
            return f"{where}: goes on after a leave"
        before = last.get(user)
        if before:
            # Kind 1. A user has one open session at a time.
            if start < before["end"]:
                return f"{where}: begins before the session before it ends"
            # Kind 1. A new session needs a reason: idle, max_length, a leave, or two sources that differ.
            if (start - before["end"] < idle and start - before["start"] <= longest
                    and (row["source"] is None or before["source"] in (None, row["source"]))
                    and not any(event["type"] == "leave" and event["time"] == before["end"] for event in near[user])):
                return f"{where}: nothing ended the session before it"
        last[user] = row
    return None


def _totals(data, output):
    events, rows, repeat = data["events"], output["sessions"], data["repeat"]
    # Kind 1. Only events without a user can be left out.
    if not 0 <= output["left_out"] <= sum(event["user"] is None for event in events):
        return "left_out is negative or more than the events without a user"
    # Kind 2. An event is a click of at most one session or left out, never both.
    total = sum(row["clicks"] for row in rows)
    if total + output["left_out"] > len(events):
        return "more clicks and left out events than events"
    # Kind 2. Every click is in a session, left out, or removed; only a click with another one on the same page at most
    # repeat seconds before it can be removed.
    earlier, single = {}, []
    for event in _in_order(events):
        if event["type"] == "click":
            seen = earlier.setdefault(event["page"], [])
            if not any(event["time"] - other["time"] <= repeat and (event["user"] is None or other["user"] is None
                                                                    or event["user"] == other["user"]) for other in seen):
                single.append(event)
            seen.append(event)
    if total + output["left_out"] < len(single):
        return "clicks are missing"
    for user in {event["user"] for event in single} - {None}:
        own = [event["time"] for event in single if event["user"] == user]
        # Kind 2. The same total for the clicks that name their user.
        if sum(row["clicks"] for row in rows if row["user"] == user) < len(own):
            return f"clicks of {user} are missing"
        # Kind 1. A click that isn't removed lies in a session of its user.
        for time in own:
            if not any(row["user"] == user and row["start"] <= time <= row["end"] for row in rows):
                return f"the click of {user} at {time} is in no session"
    return None


def _average(output):
    # Kind 1. An average lies between the shortest and the longest of "the sessions with at least two clicks".
    if output["average"] is not None:
        lengths = [row["end"] - row["start"] for row in output["sessions"] if row["clicks"] >= 2]
        if not lengths or not min(lengths) <= output["average"] <= max(lengths):
            return "average is not between the shortest and the longest length"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [_visits(data, rng), _scaled(data, rng), _same(data, rng), _limits(data, rng)]
    return [(f"{kind} {json.dumps(info)}", changed) for kind, info, changed in filter(None, made)]


def compare(name, data, output, changed, changed_output):
    kind, info = name.split(" ", 1)
    judge = {"visits": _compare_visits, "scaled": _compare_scaled, "same": _compare_same, "limits": _compare_limits}[kind]
    return judge(json.loads(info), data, output, changed, changed_output)


def _fresh(taken, wanted):
    """`wanted`, or a longer name if it is taken. The result counts as taken from then on."""
    name, number = wanted, 0
    while name in taken:
        number += 1
        name = f"{wanted[:14]}-{number}"
    taken.add(name)
    return name


def _event(time, device, user, kind, page=None, source=None):
    return {"time": time, "device": device, "user": user, "type": kind, "page": page, "source": source}


def _mixed(rng, events):
    """The events in a random order, those of the same time still in theirs."""
    order = list(range(len(events)))
    rng.shuffle(order)
    places = {}
    for index, event in enumerate(events):
        places.setdefault(event["time"], []).append(index)
    turn = {time: iter(indexes) for time, indexes in places.items()}
    return [events[next(turn[events[index]["time"]])] for index in order]


def _by_start(rows):
    return sorted(rows, key=lambda row: (row["start"], row["user"]))


def _different(want, got):
    for a, b in zip(want, got):
        if a != b:
            return f"{b} instead of {a}"
    return None if len(want) == len(got) else f"{len(got)} sessions instead of {len(want)}"


def _averages_fit(output, changed_output, more=0, added=0, factor=1):
    """Whether some total length explains both averages, if it grows by `added` over `more` sessions, or by a factor."""
    count = sum(row["clicks"] >= 2 for row in output["sessions"])
    old, new = output["average"], changed_output["average"]
    if not count:
        return old is None and (new is None if not more else new == (2 * added + more) // (2 * more))
    if old is None or new is None:
        return False
    # Totals whose average rounds to `old`, a half up.
    totals = range((2 * count * old - count + 1) // 2, (2 * count * old + count + 1) // 2)
    size = count + more
    return any((2 * (total * factor + added) + size) // (2 * size) == new for total in totals)


# Kind 3. Times, idle, max_length and repeat are multiplied by the same factor, so every time in the answer is too. All
# times between events are then multiples of the factor, so idle may be up to factor - 1 lower, max_length and repeat as
# much higher, with "idle seconds or more", "more than max_length" and "at most repeat" still saying the same.
def _scaled(data, rng):
    events = data["events"]
    if not events:
        return None
    first = min(event["time"] for event in events)
    span = max(event["time"] for event in events) - first
    top = min(1000, (LIMIT + 1) // (max(data["max_length"], data["repeat"]) + 1), LIMIT // data["idle"],
              LAST // max(1, span))
    if top < 2:
        return None
    factor = rng.choice([top, rng.randint(2, top)])
    slack = rng.choice([1, factor - 1])
    changed = {"events": [{**event, "time": (event["time"] - first) * factor} for event in events],
               "idle": data["idle"] * factor - slack, "max_length": data["max_length"] * factor + slack,
               "repeat": data["repeat"] * factor + slack}
    return "scaled", {"first": first, "factor": factor}, changed


def _compare_scaled(info, data, output, changed, changed_output):
    first, factor = info["first"], info["factor"]
    want = [{**row, "start": (row["start"] - first) * factor, "end": (row["end"] - first) * factor}
            for row in output["sessions"]]
    if reason := _different(want, changed_output["sessions"]):
        return f"all times multiplied by {factor}: {reason}"
    if output["left_out"] != changed_output["left_out"]:
        return f"all times multiplied by {factor}: left_out changed"
    # Kind 3. The lengths grow by the factor, and with them the average; "A half is rounded up."
    if not _averages_fit(output, changed_output, factor=factor):
        return f"all times multiplied by {factor}: the averages don't fit each other"
    return None


def _same(data, rng):
    events = [dict(event) for event in _in_order(data["events"])]
    if not events:
        return None
    idle = data["idle"]
    taken = {event["device"] for event in events}
    # Kind 3, no effect. "An event without a user belongs to the user of the next event after it on the same device that
    # has one": that user may be written in, or taken off where the next user on the device is the same.
    direct, named = {}, {}
    for event in reversed(events):
        device, user = event["device"], event["user"]
        if user is None:
            if direct.get(device) and rng.random() < 0.5:
                event["user"] = direct[device]
        elif named.get(device) == user and rng.random() < 0.5:
            event["user"] = None
        direct[device] = user
        if user is not None:
            named[device] = user
    # Kind 3, no effect. "All events of a user are taken together, whatever device they came from": another device for
    # events with a user that no event without one comes right before.
    before, moved = {}, [_fresh(taken, "new-1"), _fresh(taken, "new-2")]
    for event in events:
        device = event["device"]
        if event["user"] is not None and before.get(device, "") is not None and rng.random() < 0.4:
            event["device"] = _fresh(taken, "own") if len(taken) < 60 else device
        before[device] = event["user"]
    # Kind 3, no effect. A click right after itself is on the same page and 0 seconds later, so it is removed, whatever
    # its source; a second ping at the same time changes nothing; a leave after a leave is ignored.
    sources = sorted({event["source"] for event in events if event["source"]}) + [None]
    twice = []
    for event in events:
        twice.append(event)
        if event["user"] is not None and rng.random() < 0.5 and len(events) + len(twice) < 2 * MOST - 60:
            twice.append({**event, "source": rng.choice(sources) if event["type"] == "click" else None})
    if len(twice) <= MOST:
        events = twice
    first, final = events[0]["time"], {}
    for event in events:
        if event["user"] is not None:
            final[event["user"]] = event["time"]
    ahead, behind = [], []
    for user in sorted(final):
        # Kind 3, no effect. A ping or leave when no session is open is ignored.
        ahead.append(_event(max(0, first - rng.randint(0, 3)), moved[0], user, rng.choice(["ping", "leave"])))
        # Kind 3, no effect. Pings "don't move its end"; a leave idle seconds after all other events is ignored.
        kind, wait = rng.choice([("ping", idle - 1), ("ping", rng.randint(0, idle - 1)), ("leave", idle)])
        if final[user] + wait <= LAST:
            behind.append(_event(final[user] + wait, moved[1], user, kind))
    # Kind 3, the whole effect is on left_out. "If there is no such event, it is left out of everything below."
    lost = []
    end = {event["device"]: event["time"] for event in events}
    for device in rng.sample(sorted(end), min(2, len(end))):
        kind = rng.choice(["click", "ping", "leave"])
        time = min(LAST, end[device] + rng.randint(0, idle))
        lost.append(_event(time, device, None, kind, "home" if kind == "click" else None))
    if len(events) + len(ahead) + len(behind) + len(lost) <= MOST:
        events = _in_order([*ahead, *events, *behind, *lost])
    else:
        lost = []
    # Kind 3. Names mean nothing but themselves: other names for users, pages, sources and devices.
    maps = {}
    for key, pool in (("user", ["b-1", "b/1", "b1", "b", "b10", "b2", "c", "ba"]), ("page", []), ("source", []),
                      ("device", [])):
        old = sorted({event[key] for event in events if event[key] is not None})
        new, used = [], set()
        for number in range(len(old)):
            new.append(_fresh(used, pool[number] if number < len(pool) else f"{key}{number}"))
        rng.shuffle(new)
        maps[key] = dict(zip(old, new))
    # Kind 3. All times move by the same number of seconds.
    low, high = events[0]["time"], events[-1]["time"]
    shift = rng.choice([-low, LAST - high, rng.randint(-low, LAST - high)])
    for event in events:
        event["time"] += shift
        for key, names in maps.items():
            if event[key] is not None:
                event[key] = names[event[key]]
    # Kind 3, no effect. "events is in no particular order", but those with the same time keep theirs.
    info = {"lost": len(lost), "shift": shift, "users": maps["user"], "sources": maps["source"]}
    return "same", info, {**data, "events": _mixed(rng, events)}


def _compare_same(info, data, output, changed, changed_output):
    shift, users, sources = info["shift"], info["users"], info["sources"]
    want = _by_start({"user": users.get(row["user"]), "start": row["start"] + shift, "end": row["end"] + shift,
                      "clicks": row["clicks"], "source": sources.get(row["source"])} for row in output["sessions"])
    if reason := _different(want, changed_output["sessions"]):
        return f"a change without effect but on times and names: {reason}"
    if output["average"] != changed_output["average"]:
        return "a change without effect on lengths changed the average"
    if output["left_out"] + info["lost"] != changed_output["left_out"]:
        return f"{info['lost']} more events of nobody, but left_out went from {output['left_out']} to " \
               f"{changed_output['left_out']}"
    return None


# Kind 3. "Repeated clicks are removed before the sessions are formed", and "Pings and leaves between the two don't
# matter": other values for idle, max_length and the sources, and pings for leaves, leave each user's clicks as many. A new
# user's ping at the end of every device is the next event with a user, "however much later that is", for all left out.
def _limits(data, rng):
    events = data["events"]
    devices = sorted({event["device"] for event in events})
    if not events or len(events) + len(devices) > MOST:
        return None
    guest = _fresh({event["user"] for event in events}, "guest")
    end = max(event["time"] for event in events)
    late = rng.choice([LAST, rng.randint(end, LAST), min(LAST, end + data["idle"])])
    wide = rng.random() < 0.5
    changed = [{**event, "type": "ping" if event["type"] == "leave" else event["type"], "source": None}
               for event in events] + [_event(late, device, guest, "ping") for device in devices]
    limit = LIMIT if wide else 1
    return "limits", {"guest": guest, "wide": wide}, {**data, "events": changed, "idle": limit, "max_length": limit}


def _compare_limits(info, data, output, changed, changed_output):
    guest = info["guest"]
    if changed_output["left_out"] != 0:
        return "every device has a last event with a user, but events are left out"
    new = {}
    for row in changed_output["sessions"]:
        new.setdefault(row["user"], []).append(row)
    old = {}
    for row in output["sessions"]:
        old.setdefault(row["user"], []).append(row)
    if sum(row["clicks"] for row in new.pop(guest, [])) > output["left_out"]:
        return "the new user got more clicks than events were left out"
    if set(old) != set(new):
        return "other values for idle and max_length changed who has sessions"
    times = [event["time"] for event in data["events"]]
    for user in old:
        clicks = sum(row["clicks"] for row in old[user])
        if clicks != sum(row["clicks"] for row in new[user]):
            return f"other values for idle and max_length changed the number of clicks of {user}"
        # Kind 3. With idle at 1 second, a click that began a session still begins one.
        if not info["wide"] and not {row["start"] for row in old[user]} <= {row["start"] for row in new[user]}:
            return f"with idle at 1, a session of {user} no longer begins"
        # Kind 3. With idle and max_length above all times between events, and no leaves or sources, nothing ends a session.
        if info["wide"] and max(times) - min(times) < LIMIT and (
                len(new[user]) != 1 or new[user][0]["start"] != old[user][0]["start"]):
            return f"nothing ends a session, but {user} has more than one or another start"
    return None


# Kind 3. New users on new devices: everybody else's sessions stay ("All events of a user are taken together"), and what the
# few added events of each new user do is stated by the rule quoted at each visit.
def _visit(rule, idle, longest, repeat):
    """(events as (seconds, type, page, source), sessions as (start, end, clicks, source)), or None if it doesn't fit."""
    near = min(idle - 1, longest)
    if rule == "idle":
        # "the event comes idle seconds or more after the latest event of the session"
        if idle - 1 > longest:
            return [(0, "click", "p", None), (idle, "click", "q", None)], [(0, 0, 1, None), (idle, idle, 1, None)]
        late = 2 * idle - 1
        return ([(0, "click", "p", None), (idle - 1, "click", "q", None), (late, "click", "p2", None)],
                [(0, idle - 1, 2, None), (late, late, 1, None)])
    if rule in ("longest", "longest-leave"):
        # "the event comes more than max_length seconds after the first click of the session"
        if idle < 2 or longest > 6 * (idle - 1):
            return None
        pings = [(time, "ping", None, None) for time in range(idle - 1, longest, idle - 1)]
        if rule == "longest-leave":
            return ([(0, "click", "p", None), *pings, (longest, "ping", None, None), (longest + 1, "leave", None, None)],
                    [(0, 0, 1, None)])
        return ([(0, "click", "p", None), *pings, (longest, "click", "q", None), (longest + 1, "click", "p2", None)],
                [(0, longest, 2, None), (longest + 1, longest + 1, 1, None)])
    if rule == "ping":
        # "Pings keep a session from going idle, but they don't move its end."
        if not 2 <= idle <= longest:
            return None
        wait = min(idle - 1, longest - idle + 1)
        end = wait + idle - 1
        return ([(0, "click", "p", None), (wait, "ping", None, None), (end, "click", "q", None),
                 (end + idle - 1, "ping", None, None)], [(0, end, 2, None)])
    if rule == "leave":
        # "the session contains a leave"; "It ends at its last click, or at its leave"; a later leave is ignored.
        a, b = near // 2, near
        return ([(0, "click", "p", "s1"), (a, "leave", None, None), (b, "leave", None, None), (b, "click", "q", None)],
                [(0, a, 1, "s1"), (b, b, 1, None)])
    if rule == "late-leave":
        # "A ping or leave in the same situation is ignored."
        return [(0, "click", "p", None), (idle, "leave", None, None)], [(0, 0, 1, None)]
    if rule == "repeat":
        # "the last click of that user that was kept is on the same page and at most repeat seconds earlier"
        if repeat + 1 > near:
            return None
        return ([(0, "click", "p", None), (repeat, "click", "p", "s1"), (repeat + 1, "click", "p", "s2")],
                [(0, repeat + 1, 2, "s2")])
    if rule == "repeat-idle":
        # "Repeated clicks are removed before the sessions are formed."
        if repeat < idle:
            return None
        return [(0, "click", "p", "s1"), (repeat, "click", "p", "s2")], [(0, 0, 1, "s1")]
    if rule == "repeat-leave":
        # "Pings and leaves between the two don't matter."
        end = min(near, repeat)
        return ([(0, "click", "p", None), (end, "leave", None, None), (end, "click", "p", "s1")], [(0, end, 1, None)])
    if rule == "repeat-stale":
        # "Removed clicks play no part in the sessions."
        if repeat < 1 or idle < 2:
            return None
        return ([(0, "click", "p", None), (min(repeat, idle - 1), "click", "p", None), (idle, "click", "q", None)],
                [(0, 0, 1, None), (idle, idle, 1, None)])
    if rule == "back":
        # Only "the last click of that user that was kept" counts for a repeated click.
        end = min(near, repeat)
        return ([(0, "click", "p", None), (end // 2, "click", "q", None), (end, "click", "p", None)],
                [(0, end, 3, None)])
    if rule == "source":
        # "A click also ends the open session if it has a source, the session has one too, and the two differ."
        a, b, c = near // 3, near // 2, near
        return ([(0, "click", "p", None), (a, "click", "q", "s1"), (b, "click", "p", None), (c, "click", "q", "s2"),
                 (c, "click", "p", None)], [(0, b, 3, "s1"), (c, c, 2, "s2")])
    if rule == "same-start":
        # Sessions with the same start and "of the same user stay in the order in which they began"
        return ([(0, "click", "p", "s2"), (0, "click", "q", None), (0, "click", "p", "s1")],
                [(0, 0, 2, "s2"), (0, 0, 1, "s1")])
    raise ValueError(rule)


RULES = ["idle", "longest", "longest-leave", "ping", "leave", "late-leave", "repeat", "repeat-idle", "repeat-leave",
         "repeat-stale", "back", "source", "same-start"]
NAMES = ["a-c", "a/c", "ac", "a0", "a11", "a9", "c", "0", "zz", "a", "nobody", "x-1", "x/1"]


def _visits(data, rng):
    idle, longest, repeat = data["idle"], data["max_length"], data["repeat"]
    events = data["events"]
    users = {event["user"] for event in events}
    devices = {event["device"] for event in events}
    names = rng.sample(NAMES, len(NAMES))
    room = LAST - longest - 3 * idle - repeat - 1
    starts = [event["time"] for event in events if event["time"] <= room] or [rng.randint(0, room)]
    base = rng.choice(starts)
    added, stays = [], {}
    for rule in rng.sample(RULES, len(RULES)):
        visit = _visit(rule, idle, longest, repeat)
        if visit is None or len(stays) == 10 or len(events) + len(added) + len(visit[0]) > MOST:
            continue
        user = _fresh(users, names.pop())
        start = rng.choice([base, base, rng.choice(starts)])
        own = [_fresh(devices, "d1"), _fresh(devices, "d2")]
        for seconds, kind, page, source in visit[0]:
            added.append(_event(start + seconds, rng.choice(own), user, kind, page, source))
        stays[user] = [rule, start]
    if not stays:
        return None
    return "visits", stays, {**data, "events": _mixed(rng, _in_order([*events, *added]))}


def _compare_visits(stays, data, output, changed, changed_output):
    rows = changed_output["sessions"]
    if reason := _different(output["sessions"], [row for row in rows if row["user"] not in stays]):
        return f"new users on new devices changed the sessions of others: {reason}"
    more = added = 0
    for user, (rule, start) in stays.items():
        _, sessions = _visit(rule, data["idle"], data["max_length"], data["repeat"])
        want = [{"user": user, "start": start + a, "end": start + b, "clicks": clicks, "source": source}
                for a, b, clicks, source in sessions]
        if reason := _different(want, [row for row in rows if row["user"] == user]):
            return f"added visit, rule {rule}: {reason}"
        more += sum(clicks >= 2 for _, _, clicks, _ in sessions)
        added += sum(b - a for a, b, clicks, _ in sessions if clicks >= 2)
    if output["left_out"] != changed_output["left_out"]:
        return "events of new users changed left_out"
    # Kind 3. "The average is taken over the sessions with at least two clicks": the added ones join it, single clicks don't.
    if not _averages_fit(output, changed_output, more=more, added=added):
        return "the average doesn't fit the one before the visits were added"
    return None
