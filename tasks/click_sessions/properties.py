"""What must hold for any right answer. The number before each property is its kind in the brief."""
KEYS = {"user", "start", "end", "clicks", "source"}
LAST = 2_000_000_000


def _whole(value):
    return type(value) is int and value >= 0


def _by_user(sessions):
    found = {}
    for session in sessions:
        found.setdefault(session["user"], []).append(session)
    return found


def _leaves(data):
    return {(event["user"], event["time"]) for event in data["events"] if event["type"] == "leave"}


def check(data, output):
    # 1, "Output": shape and types.
    if type(output) is not dict or set(output) != {"sessions", "average", "left_out"}:
        return "not an object with the right keys"
    sessions, average = output["sessions"], output["average"]
    if type(sessions) is not list or not all(type(s) is dict and set(s) == KEYS for s in sessions):
        return "a session does not have the right keys"
    events = data["events"]
    clicks = [event for event in events if event["type"] == "click"]
    # 1, names and times that occur in the input: "a session starts at its first click. It ends at its last click, or at
    # its leave".
    users = {event["user"] for event in events} - {None}
    sources = {event["source"] for event in events}
    starts = {event["time"] for event in clicks}
    ends = starts | {event["time"] for event in events if event["type"] == "leave"}
    for s in sessions:
        if not (_whole(s["start"]) and _whole(s["end"]) and _whole(s["clicks"])) or s["clicks"] < 1:
            return "a start, end or number of clicks is not a whole number, or a session has no click"
        if s["user"] not in users or s["source"] not in sources:
            return "a user or source that does not occur"
        if s["start"] not in starts or s["end"] not in ends:
            return "a session starts or ends when nothing was clicked"
        # 1, "more than max_length seconds after the first click": a bound on the length.
        if not s["start"] <= s["end"] <= s["start"] + data["max_length"]:
            return "a session ends before it starts, or lasts too long"
    # 1, no more clicks in the sessions than there are.
    if sum(s["clicks"] for s in sessions) > len(clicks):
        return "more clicks than there are"
    # 1, "sorted by start, those with the same start by user".
    order = [(s["start"], s["user"]) for s in sessions]
    if order != sorted(order):
        return "the sessions are not sorted"
    # 1, `left_out` counts events without a user.
    if not _whole(output["left_out"]) or output["left_out"] > sum(event["user"] is None for event in events):
        return "more events left out than have no user"
    # 1, "over the sessions with at least two clicks": the average lies between the shortest and longest of them.
    lengths = [s["end"] - s["start"] for s in sessions if s["clicks"] >= 2]
    if (average is None) != (not lengths) or lengths and not (
            type(average) is int and min(lengths) <= average <= max(lengths)):
        return "the average is not between the shortest and the longest session"
    # 1, "the session has ended before an event if ...": sessions of a user don't overlap, and there is a reason why the
    # later one did not go on from the earlier. The idle time is a bound only: pings may have come after `end`.
    leaves = _leaves(data)
    for one, two in _pairs(sessions):
        if two["start"] < one["end"]:
            return "two sessions of a user overlap"
        if two["start"] - one["end"] < data["idle"] and not _other_reason(one, two, data, leaves):
            return "a session ended without a reason"
    return None


def _pairs(sessions):
    return [pair for own in _by_user(sessions).values() for pair in zip(own, own[1:])]


def _other_reason(one, two, data, leaves):
    """Could session `one` have ended before `two` for another reason than idle time?"""
    return ((one["user"], one["end"]) in leaves or (None, one["end"]) in leaves
            or two["start"] - one["start"] > data["max_length"]
            or None not in (one["source"], two["source"]) and one["source"] != two["source"])


def _signed_in(data):
    """The events in order as [event, place], those without a user under the name of the next user on their device."""
    order = sorted(range(len(data["events"])), key=lambda i: data["events"][i]["time"])
    following, found = {}, []
    for i in reversed(order):
        event = data["events"][i]
        if event["user"] is None:
            event = {**event, "user": following.get(event["device"])}
        else:
            following[event["device"]] = event["user"]
        found.append(event)
    return found[::-1]


def _own_events(data):
    own = {}
    for event in _signed_in(data):
        if event["user"] is not None:
            own.setdefault(event["user"], []).append(event)
    return own


def _extra(time, user, kind, page=None, source=None, device="new"):
    return {"time": time, "device": device, "user": user, "type": kind, "page": page, "source": source}


def changes(data, rng):
    found = []
    if data["events"]:
        found.append(_spread(data, rng))
    if data["idle"] > 1:
        pings = _signs_of_life(data)
        if len(data["events"]) + len(pings) <= 300:
            found.append(("pings all through", {**data, "events": data["events"] + pings}))
    found.append(("repeats and leaves", {**data, "events": data["events"] + _repeats_and_leaves(data, rng)}))
    return found


def _spread(data, rng):
    events = _signed_in(data)
    first = events[0]["time"]
    places, most = [], 0
    for i, event in enumerate(events):
        same = i > 0 and events[i - 1]["time"] == event["time"]
        places.append(places[-1] + 1 if same else 0)
        most = max(most, places[-1])
    # Times are multiplied by `times`, and events of the same time then get 0, 1, 2, ... up to `most` added. The three
    # limits are set so that every comparison with them comes out as before.
    times = 2 * most + 2 + rng.randint(0, 3)
    shift = rng.randint(0, LAST - (events[-1]["time"] - first) * times - most)
    moved = []
    for event, place in zip(events, places):
        device = event["device"] if event["user"] is None else rng.choice(["n1", "n2", "n3"])
        moved.append({**event, "time": (event["time"] - first) * times + place + shift, "device": device})
    rng.shuffle(moved)
    return f"spread {times} {most}", {
        "events": moved, "idle": data["idle"] * times - most, "max_length": data["max_length"] * times + most,
        "repeat": data["repeat"] * times + most}


def _signs_of_life(data):
    pings, step = [], data["idle"] - 1
    for user, events in _own_events(data).items():
        latest, page = events[0]["time"], None
        for event in events:
            while event["time"] - latest > step:
                latest += step
                pings.append(_extra(latest, user, "ping"))
            # A click on the same page as the one before may be a repeated one, which is no sign of life.
            if event["type"] != "click" or event["page"] != page:
                latest = event["time"]
            page = event["page"] or page
    return pings


def _repeats_and_leaves(data, rng):
    repeats, leaves = [], []
    for user, events in _own_events(data).items():
        clicks = [event for event in events if event["type"] == "click"]
        for n, click in enumerate(clicks):
            if n and clicks[n - 1]["page"] == click["page"]:
                continue  # it may itself be removed
            # A click on another page than the one before is kept, so one just after it on the same page is removed.
            room = data["repeat"]
            if n + 1 < len(clicks):
                room = min(room, clicks[n + 1]["time"] - click["time"] - 1)
            if room >= 0:
                later = rng.choice([room, room, rng.randint(0, room)])
                repeats.append(_extra(click["time"] + later, user, "click", click["page"], rng.choice([None, "ad", "x"])))
        later = rng.choice([1, data["idle"] - 1, data["idle"] - 1, data["idle"], rng.randint(1, data["idle"])])
        leaves.append(_extra(events[-1]["time"] + max(1, later), user, "leave"))
    nobody = [_extra(data["events"][0]["time"], None, *kind, device="nobody")
              for kind in rng.sample([("ping",), ("leave",), ("click", "home", "ad")], 2)] if data["events"] else []
    room = 300 - len(data["events"]) - len(leaves) - len(nobody)
    return rng.sample(repeats, min(room, len(repeats))) + leaves + nobody


def compare(name, data, output, changed, changed_output):
    if name.startswith("spread"):
        return _compare_spread(name, data, output, changed, changed_output)
    old, new = _by_user(output["sessions"]), _by_user(changed_output["sessions"])
    if name == "pings all through":
        # 3, "pings keep a session from going idle": with a ping before every `idle` seconds are over, no session ends for
        # idle time any more, so each must have another reason. Pings are no clicks and change nobody's number of them.
        for one, two in _pairs(changed_output["sessions"]):
            if not _other_reason(one, two, data, _leaves(data)):
                return "a session went idle in spite of the pings"
        if output["left_out"] != changed_output["left_out"] or old.keys() != new.keys():
            return "pings changed who has sessions or what is left out"
        if any(sum(s["clicks"] for s in old[user]) != sum(s["clicks"] for s in new[user]) for user in old):
            return "pings changed the number of clicks"
        return None
    # 3, "removed clicks play no part in the sessions": a click on the same page within `repeat` seconds of one that is
    # kept has no effect. "Ends at its leave": a leave added after all events of a user is the end of the last session if
    # that is still open, and is ignored otherwise. Events of nobody only add to `left_out`.
    added = changed["events"][len(data["events"]):]
    if changed_output["left_out"] != output["left_out"] + sum(event["user"] is None for event in added):
        return "events without a user were not left out"
    if old.keys() != new.keys():
        return "other users have sessions"
    leaves = {event["user"]: event["time"] for event in added if event["type"] == "leave" and event["user"]}
    last_events = {user: events[-1]["time"] for user, events in _own_events(data).items()}
    for user, own in old.items():
        if own[:-1] != new[user][:-1] or {**own[-1], "end": 0} != {**new[user][-1], "end": 0}:
            return "repeated clicks changed a session"
        start, end, leave, latest = own[-1]["start"], own[-1]["end"], leaves[user], last_events[user]
        in_time = leave - latest < data["idle"] and leave - start <= data["max_length"]
        closed = (user, end) in _leaves(data) or (None, end) in _leaves(data)
        allowed = {end} if not in_time else {leave} if end == latest and not closed else {end, leave}
        if new[user][-1]["end"] not in allowed:
            return "a leave after the last event is not the end of the session, or a session that had ended was changed"
    if output["sessions"] == changed_output["sessions"] and output["average"] != changed_output["average"]:
        return "the same sessions have another average"
    return None


def _compare_spread(name, data, output, changed, changed_output):
    # 3, "events with the same time are taken in the order in which they are listed", "in no particular order", "all events
    # of a user are taken together, whatever device", "belongs to the user of the next event on the same device": times are
    # multiplied and equal ones spread in the order they are listed, users are filled in, devices and the order of the list
    # changed. All sessions stay, with multiplied times.
    times, most = map(int, name.split()[1:])
    first, shift = (min(event["time"] for event in d["events"]) for d in (data, changed))

    def back(time):
        return (time - shift) // times + first

    sessions = [{**s, "start": back(s["start"]), "end": back(s["end"])} for s in changed_output["sessions"]]
    sessions.sort(key=lambda s: (s["start"], s["user"]))
    if sessions != output["sessions"] or output["left_out"] != changed_output["left_out"]:
        return "the same events with their times spread, users filled in and devices changed give other sessions"
    old, new = output["average"], changed_output["average"]
    if (old is None) != (new is None) or old is not None and 2 * abs(new - old * times) > 2 * most + times + 1:
        return "the average was not multiplied like the times"
    return None
