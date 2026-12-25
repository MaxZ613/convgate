"""The reference answer, and the check the graders use. Every input has exactly one answer."""


def _by_user(events):
    """({user: events in order}, number of events that belong to nobody)."""
    ordered = sorted(events, key=lambda event: event["time"])
    owners = [event["user"] for event in ordered]
    following = {}  # {device: user of the next event that has one}
    for i in reversed(range(len(ordered))):
        device = ordered[i]["device"]
        if owners[i] is None:
            owners[i] = following.get(device)
        else:
            following[device] = owners[i]
    users = {}
    for owner, event in zip(owners, ordered):
        users.setdefault(owner, []).append(event)
    return users, len(users.pop(None, []))


def _without_repeats(events, repeat):
    kept = None
    for event in events:
        if event["type"] == "click":
            if kept and kept["page"] == event["page"] and event["time"] - kept["time"] <= repeat:
                continue
            kept = event
        yield event


def _sessions(user, events, idle, max_length):
    found = []
    latest, left = None, False  # of the session begun last: its latest event, and whether it holds a leave
    for event in events:
        time, source = event["time"], event["source"]
        now = found[-1] if found else None
        over = now is None or left or time - latest >= idle or time - now["start"] > max_length
        if event["type"] != "click":
            if not over:
                latest = time
                if event["type"] == "leave":
                    left = True
                    now["end"] = time
            continue
        if over or (source is not None and now["source"] is not None and source != now["source"]):
            now = {"user": user, "start": time, "end": time, "clicks": 0, "source": None}
            found.append(now)
            left = False
        latest = now["end"] = time
        now["clicks"] += 1
        if now["source"] is None:
            now["source"] = source
    return found


def reference(data):
    users, left_out = _by_user(data["events"])
    sessions = []
    for user in sorted(users):
        events = _without_repeats(users[user], data["repeat"])
        sessions += _sessions(user, events, data["idle"], data["max_length"])
    sessions.sort(key=lambda row: row["start"])
    lengths = [row["end"] - row["start"] for row in sessions if row["clicks"] >= 2]
    average = (2 * sum(lengths) + len(lengths)) // (2 * len(lengths)) if lengths else None
    return {"sessions": sessions, "average": average, "left_out": left_out}


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    return _difference(output, reference(data), "output")


def _difference(got, want, where):
    """The first place where two JSON values differ, or None. 1, 1.0 and true all differ."""
    if type(got) is not type(want):
        return f"{where}: {type(want).__name__} expected"
    if type(want) is dict:
        if got.keys() != want.keys():
            return f"{where}: not the keys {', '.join(want)}"
        pairs = [(got[key], want[key], f"{where}.{key}") for key in want]
    elif type(want) is list:
        if len(got) != len(want):
            return f"{where}: {len(want)} entries expected"
        pairs = [(a, b, f"{where}[{i}]") for i, (a, b) in enumerate(zip(got, want))]
    else:
        return None if got == want else f"{where}: not {want}"
    return next((reason for pair in pairs if (reason := _difference(*pair))), None)
