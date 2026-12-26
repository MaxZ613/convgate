"""Properties of right answers to click_sessions. Kinds: 1 plain fact or bound, 2 conserved total, 3 effect of a change."""
import random

LAST_TIME, LARGEST, MOST = 2_000_000_000, 1_000_000, 300
LETTERS = "abcxyz019-/"


# ---------------------------------------------------------------- facts about one output

def check(data, output):
    return _shape(output) or _order(output["sessions"]) or _against_input(data, output) or _average_bounds(output)


def _shape(output):
    # Kind 1. Output: exactly the keys shown, numbers are integers, source and average may be null.
    if type(output) is not dict or set(output) != {"sessions", "average", "left_out"}:
        return "not the keys sessions, average and left_out"
    if type(output["left_out"]) is not int or output["left_out"] < 0:
        return "left_out is not a count"
    if output["average"] is not None and (type(output["average"]) is not int or output["average"] < 0):
        return "average is neither null nor a whole number from 0"
    if type(output["sessions"]) is not list:
        return "sessions is not a list"
    for row in output["sessions"]:
        if type(row) is not dict or set(row) != {"user", "start", "end", "clicks", "source"}:
            return "a session without exactly the keys shown"
        if type(row["user"]) is not str or not (row["source"] is None or type(row["source"]) is str):
            return "a session's user or source has the wrong type"
        if any(type(row[key]) is not int for key in ("start", "end", "clicks")):
            return "a session's start, end or clicks is not an integer"
        if row["clicks"] < 1:
            return "a session without a click"
    return None


def _order(rows):
    # Kind 1. Output: sorted by start, then by user.
    keys = [(row["start"], row["user"]) for row in rows]
    if keys != sorted(keys):
        return "sessions are not sorted by start and user"
    # Kind 1. Sessions: one user's sessions follow each other, so none starts before the previous one's end.
    ends = {}
    for row in rows:
        if row["start"] < ends.get(row["user"], 0):
            return "two sessions of a user overlap"
        ends[row["user"]] = row["end"]
    return None


def _against_input(data, output):
    events, rows = data["events"], output["sessions"]
    # Kind 1. Users: only events without a user can be left out.
    if output["left_out"] > sum(event["user"] is None for event in events):
        return "more events left out than there are without a user"
    # Kind 2. Output: no click is counted in two sessions or made up.
    if sum(row["clicks"] for row in rows) > sum(event["type"] == "click" for event in events):
        return "more clicks in the sessions than in the input"
    # Kind 1. Users: every user of a session occurs in the input.
    if not {row["user"] for row in rows} <= {event["user"] for event in events}:
        return "a user who is not in the input"
    # Kind 1. Sessions: a user who clicked while signed in has at least one session.
    if not {event["user"] for event in events if event["type"] == "click"} - {None} <= {row["user"] for row in rows}:
        return "a user with a click but no session"
    for row in rows:
        start, end = row["start"], row["end"]
        # Kind 1. Sessions: nothing later than max_length after the first click belongs to a session.
        if not 0 <= end - start <= data["max_length"]:
            return "a session that ends before its start or is too long"
        inside = [event for event in events if start <= event["time"] <= end and event["user"] in (row["user"], None)]
        clicks = [event for event in inside if event["type"] == "click"]
        # Kind 1. Sessions: it starts at a click and ends at a click or a leave.
        if not any(event["time"] == start for event in clicks):
            return "a session starts where there is no click"
        if not any(event["time"] == end and event["type"] != "ping" for event in inside):
            return "a session ends where there is no click or leave"
        # Kind 1. Output: its clicks lie between its start and its end.
        if row["clicks"] > len(clicks):
            return "more clicks in a session than between its start and end"
        # Kind 1. Sessions: its source is the source of one of its clicks.
        if row["source"] is not None and all(event["source"] != row["source"] for event in clicks):
            return "a source that no click in the session has"
    return None


def _average_bounds(output):
    # Kind 1. Average length: an average lies between the shortest and the longest length it is taken over.
    lengths = [row["end"] - row["start"] for row in output["sessions"] if row["clicks"] >= 2]
    if lengths and output["average"] is not None and not min(lengths) <= output["average"] <= max(lengths):
        return "the average is outside the lengths of the sessions"
    return None


# ---------------------------------------------------------------- changes

def changes(data, rng):
    made = []
    for kind, build in BUILD.items():
        seed = rng.randrange(1_000_000_000)
        built = build(data, random.Random(seed))
        if built:
            made.append((f"{kind} {seed}", built[0]))
    return made


def compare(name, data, output, changed, changed_output):
    """The seed in the name gives back what the change did."""
    kind, seed = name.rsplit(" ", 1)
    _, effect = BUILD[kind](data, random.Random(int(seed)))
    return COMPARE[kind](effect, output, changed_output)


# --- the same visits, written differently

def _same(data, rng):
    # Kind 3. No rule depends on where time begins, on the unit of time, on the names, or on the order in which events
    # of different times are listed.
    events = data["events"]
    times = [event["time"] for event in events] or [0]
    low, span = min(times), max(times) - min(times)
    unit = rng.choice([1, 2, 2, 2, 3, 10])
    limits = [data["idle"], data["max_length"], data["repeat"]]
    if span * unit > LAST_TIME or (max(limits) + 1) * unit > LARGEST:
        unit = 1
    room = LAST_TIME - span * unit
    begin = rng.choice([0, min(room, rng.randint(1, 1000)), rng.randint(0, room)])
    # Kind 3. When all times are multiples of the unit, limits between two multiples act like the multiple itself:
    # `idle` or more, more than `max_length`, at most `repeat`.
    idle, longest, repeat = (limit * unit for limit in limits)
    slack = unit - 1
    idle -= rng.choice([0, slack, slack])
    longest += rng.choice([0, slack, slack])
    repeat += rng.choice([0, slack, slack])

    names = {key: _renaming(rng, [event[key] for event in events]) for key in ("device", "user", "page", "source")}
    new = [{"time": (event["time"] - low) * unit + begin, "type": event["type"],
            **{key: names[key][event[key]] for key in names}} for event in events]

    # Items without an effect.
    space = MOST - len(new)
    users = [name for name in names["user"].values() if name is not None]
    extra = _Fresh(rng, names["device"].values())
    first, last = begin, begin + span * unit
    own = [i for i, event in enumerate(new) if event["type"] == "click" and event["user"] is not None]
    for i in sorted(rng.sample(own, min(len(own), 3, space)), reverse=True):
        # Kind 3. Repeated clicks: a second click of the user on the same page in the same second is removed, whatever
        # its source and device.
        new.insert(i + 1, {**new[i], "device": extra.name(), "source": rng.choice(["again", None])})
        space -= 1
    if users and space >= 1:
        # Kind 3. Sessions: a ping or leave when no session is open is ignored; here before everything else.
        new.insert(0, _event(max(0, first - rng.randint(0, 2)), extra.name(), rng.choice(users),
                             rng.choice(["ping", "leave"])))
        space -= 1
    if users and space >= 2 and last + idle + 1 <= LAST_TIME:
        # Kind 3. Sessions: the same, `idle` seconds or more after everything else.
        user, device = rng.choice(users), extra.name()
        new.append(_event(last + idle, device, user, "ping"))
        new.append(_event(last + idle + 1, device, user, rng.choice(["ping", "leave"])))
        space -= 2
    # Kind 3. Users: events on a device where nobody ever signs in are left out, and counted in left_out.
    nobody = min(space, rng.randint(0, 3))
    device = extra.name()
    for _ in range(nobody):
        new.append(_event(rng.randint(first, last), device, None, *rng.choice([("click", "home", "mail"), ("ping",),
                                                                                ("leave",)])))
    changed = {"events": _mixed(rng, new), "idle": idle, "max_length": longest, "repeat": repeat}
    return changed, (low, unit, begin, names, nobody)


def _compare_same(effect, output, changed_output):
    low, unit, begin, names, nobody = effect
    wanted = [{"user": names["user"][row["user"]], "start": (row["start"] - low) * unit + begin,
               "end": (row["end"] - low) * unit + begin, "clicks": row["clicks"], "source": names["source"][row["source"]]}
              for row in output["sessions"]]
    wanted.sort(key=lambda row: (row["start"], row["user"]))
    if changed_output["sessions"] != wanted:
        return "other sessions for the same visits with other names, times and order"
    if changed_output["left_out"] != output["left_out"] + nobody:
        return "left_out did not change by the number of added events without a user"
    # Kind 3. Average length: it scales with the unit of time, up to the rounding of both averages.
    old, new = output["average"], changed_output["average"]
    if (old is None) != (new is None):
        return "an average for only one of two inputs with the same visits"
    if old is not None and (abs(new - old * unit) * 2 > unit + 1 if unit > 1 else new != old):
        return "the average did not scale with the times"
    return None


# --- new visitors

def _visitors(data, rng):
    # Kind 3. Users, Sessions: users are independent of each other, so new users on new devices add their own sessions
    # and change nothing else. What each adds is stated at `VISITS`.
    visits = [visit(rng, data["idle"], data["max_length"], data["repeat"]) for visit in rng.sample(VISITS, len(VISITS))]
    return _joined(data, rng, data["events"], [visit for visit in visits if visit])


def _compare_visitors(effect, output, changed_output):
    added, users, nobody = effect
    rows = changed_output["sessions"]
    if [row for row in rows if row["user"] not in users] != output["sessions"]:
        return "new users on new devices changed the sessions of others"
    if changed_output["left_out"] != output["left_out"] + nobody:
        return "left_out did not change by the number of added events that belong to nobody"
    return _compare_added(added, rows)


def _compare_added(added, rows):
    for user, (reason, wanted) in added.items():
        if [(row["start"], row["end"], row["clicks"], row["source"]) for row in rows if row["user"] == user] != wanted:
            return f"new user {user}: {reason}"
    return None


# --- everybody signed out

def _signed_out(data, rng):
    # Kind 3. Users: without any signed-in user every event is left out, so only the new visitors have sessions.
    events = [{**event, "user": None} for event in data["events"]]
    visits, average = _average_visits(rng, min(data["idle"] - 1, data["max_length"]))
    built = _joined(data, rng, events, visits)
    if not built or len(built[1][0]) < len(visits):
        return None
    return built[0], (*built[1], average, len(events))


def _average_visits(rng, longest):
    """Visits, and the average they lead to."""
    def visit(length, end="click"):
        events = [(0, 0, 0, "click", "a", None), (0 if end == "leave" else length, 0, 0, "click", "b", None)]
        if end == "leave":
            events.append((length, 0, 0, "leave", None, None))
        return "two clicks make one session", events, [(0, 0, length, 2, None)], 0

    # Kind 3. Average length: sessions with one click don't count, also when a leave makes them longer.
    single = ("a click and a leave make one session", [(0, 0, 0, "click", "a", None), (longest, 0, 0, "leave", None, None)],
              [(0, 0, longest, 1, None)], 0)
    singles = [single] * rng.randint(1, 2)
    choice = rng.random()
    if choice < 0.12:
        return singles, None
    end = rng.choice(["click", "leave"])
    if longest < 1 or choice < 0.25:
        # Kind 3. Average length: visits of one length have that length as their average, also when it is 0.
        length = rng.choice([0, longest])
        return singles + [visit(length, end)] * rng.randint(1, 2), length
    length = rng.randrange(0, min(longest, 1000), 2)
    if choice < 0.8:
        # Kind 3. Average length: a half is rounded up.
        return singles + [visit(length, end), visit(length + 1)], length + 1
    # Kind 3. Average length: rounded to the nearest whole second.
    more = rng.choice([0, 1])
    return singles + [visit(length), visit(length + more, end), visit(length + 1)], length + more


def _compare_signed_out(effect, output, changed_output):
    added, users, nobody, average, everything = effect
    rows = changed_output["sessions"]
    if any(row["user"] not in users for row in rows):
        return "a session of a user who no longer occurs"
    if changed_output["left_out"] != everything + nobody:
        return "not every event was left out after all users signed out"
    if changed_output["average"] != average:
        return "the average is not that of the visitors who are left"
    return _compare_added(added, rows)


# ---------------------------------------------------------------- what a new visitor adds
#
# Each visit returns (what the spec says, events, sessions, events that belong to nobody), or None if the limits leave no
# room for it. Event: (time, who, device, type, page, source), `who` None for no user. Session: (who, start, end, clicks,
# source). Times count from the visit's own beginning.

def _click(time, page, source=None, who=0, device=0):
    return (time, who, device, "click", page, source)


def _ping(time, who=0, device=0):
    return (time, who, device, "ping", None, None)


def _leave(time, who=0, device=0):
    return (time, who, device, "leave", None, None)


def _upto(rng, top):
    return rng.choice([0, top, rng.randint(0, top)])


def _two(rng, idle, longest):
    """Two times, the first 0 or later, that leave a session begun at 0 open."""
    one = _upto(rng, min(idle - 1, longest))
    return one, one + _upto(rng, min(idle - 1, longest - one))


def _steps(rng, idle, end):
    """Times from 0 to before `end`, less than `idle` apart, or None if that takes too many."""
    if idle < 2 or end > 12 * (idle - 1):
        return None
    return list(range(idle - 1, end, idle - 1))


def _idle_reached(rng, idle, longest, repeat):
    # Kind 3. Sessions: an event `idle` seconds after the latest one finds the session ended; the new one has its own source.
    return ("a click after idle seconds begins a new session", [_click(0, "a", "x"), _click(idle, "b")],
            [(0, 0, 0, 1, "x"), (0, idle, idle, 1, None)], 0)


def _idle_not_reached(rng, idle, longest, repeat):
    # Kind 3. Sessions: before `idle` seconds have passed the session goes on, whatever the device.
    time = min(idle - 1, longest)
    return ("a click before idle seconds belongs to the session", [_click(0, "a"), _click(time, "b", device=1)],
            [(0, 0, time, 2, None)], 0)


def _ping_keeps(rng, idle, longest, repeat):
    # Kind 3. Sessions: pings keep a session from going idle.
    one = min(idle - 1, longest)
    two = one + min(idle - 1, longest - one)
    return ("a ping keeps the session from going idle", [_click(0, "a"), _ping(one), _click(two, "b")],
            [(0, 0, two, 2, None)], 0)


def _ping_no_end(rng, idle, longest, repeat):
    # Kind 3. Sessions: pings don't move the end; `idle` counts from the ping.
    time = min(idle - 1, longest)
    return ("pings don't move the end of a session", [_click(0, "a"), _ping(time), _click(time + idle, "b")],
            [(0, 0, 0, 1, None), (0, time + idle, time + idle, 1, None)], 0)


def _late_ping(rng, idle, longest, repeat):
    # Kind 3. Sessions: a ping or leave after the session has ended is ignored, so it keeps nothing open.
    signal = rng.choice([_ping, _leave])
    return ("a ping or leave after the end is ignored", [_click(0, "a"), signal(idle), _click(idle + 1, "b")],
            [(0, 0, 0, 1, None), (0, idle + 1, idle + 1, 1, None)], 0)


def _longest_reached(rng, idle, longest, repeat):
    # Kind 3. Sessions: an event `max_length` after the first click still belongs, one more than that doesn't.
    steps = _steps(rng, idle, longest)
    if steps is None:
        return None
    return ("a session lasts up to max_length and no longer",
            [_click(0, "a"), *map(_ping, steps), _click(longest, "b"), _click(longest + 1, "c")],
            [(0, 0, longest, 2, None), (0, longest + 1, longest + 1, 1, None)], 0)


def _longest_leave(rng, idle, longest, repeat):
    # Kind 3. Sessions: the same for a leave, which is the end of the session only if it belongs to it.
    steps = _steps(rng, idle, longest + 1)
    if steps is None:
        return None
    late = rng.choice([0, 1])
    return ("a leave ends the session only up to max_length",
            [_click(0, "a"), *map(_ping, steps), _leave(longest + late)],
            [(0, 0, 0 if late else longest, 1, None)], 0)


def _after_leave(rng, idle, longest, repeat):
    # Kind 3. Sessions: a leave is the session's end, and a click after it begins a new one, also in the same second.
    one, two = _two(rng, idle, longest)
    return ("a click after a leave begins a new session", [_click(0, "a", "y"), _leave(one), _click(one, "b", "x")],
            [(0, 0, one, 1, "y"), (0, one, one, 1, "x")], 0)


def _second_leave(rng, idle, longest, repeat):
    # Kind 3. Sessions: after a leave the session has ended, so further pings and leaves are ignored.
    one, two = _two(rng, idle, longest)
    return ("a ping or leave after a leave is ignored", [_click(0, "a"), _leave(one), _ping(one), _leave(two)],
            [(0, 0, one, 1, None)], 0)


def _other_source(rng, idle, longest, repeat):
    # Kind 3. Sessions: a click with another source than the session's begins a new one; a click without one doesn't.
    one, two = _two(rng, idle, longest)
    return ("a click with another source begins a new session",
            [_click(0, "a", "y"), _click(one, "b"), _click(two, "c", "x")],
            [(0, 0, one, 2, "y"), (0, two, two, 1, "x")], 0)


def _late_source(rng, idle, longest, repeat):
    # Kind 3. Sessions: the first source that any click has is the session's and doesn't end it; another one does.
    one, two = _two(rng, idle, longest)
    return ("the first source of any click is the session's",
            [_click(0, "a"), _click(one, "b", "x"), _click(two, "c", "x"), _click(two, "d", "y")],
            [(0, 0, two, 3, "x"), (0, two, two, 1, "y")], 0)


def _repeat_removed(rng, idle, longest, repeat):
    # Kind 3. Repeated clicks: a click on the same page up to `repeat` seconds later plays no part, nor does its source;
    # pings between the two don't matter.
    return ("a repeated click plays no part", [_click(0, "a"), _ping(0), _click(repeat, "a", "x", device=1)],
            [(0, 0, 0, 1, None)], 0)


def _repeat_not_latest(rng, idle, longest, repeat):
    # Kind 3. Repeated clicks: a removed click plays no part, so `idle` doesn't count from it.
    return ("a removed click keeps nothing open",
            [_click(0, "a"), _click(min(repeat, idle - 1), "a"), _click(idle, "b")],
            [(0, 0, 0, 1, None), (0, idle, idle, 1, None)], 0)


def _repeat_leave(rng, idle, longest, repeat):
    # Kind 3. Repeated clicks: a leave between the two doesn't matter either.
    return ("a repeated click after a leave plays no part", [_click(0, "a"), _leave(0), _click(repeat, "a")],
            [(0, 0, 0, 1, None)], 0)


def _repeat_kept(rng, idle, longest, repeat):
    # Kind 3. Repeated clicks: `repeat` counts from the last click that was kept, not from a removed one.
    time = repeat + 1
    if time >= idle or time > longest:
        return ("a removed click keeps nothing open", [_click(0, "a"), _click(repeat, "a"), _click(time, "a")],
                [(0, 0, 0, 1, None), (0, time, time, 1, None)], 0)
    return ("repeat counts from the last kept click", [_click(0, "a"), _click(repeat, "a"), _click(time, "a")],
            [(0, 0, time, 2, None)], 0)


def _other_page(rng, idle, longest, repeat):
    # Kind 3. Repeated clicks: only the last kept click matters, so going back to a page is no repeat.
    return ("a click back on an earlier page is no repeat", [_click(0, "a"), _click(0, "b"), _click(0, "a")],
            [(0, 0, 0, 3, None)], 0)


def _signed_in_later(rng, idle, longest, repeat):
    # Kind 3. Users: a click without a user belongs to the next user on the device, however much later and by whatever event.
    return ("an event without a user belongs to the next user on its device",
            [_click(0, "a", "x", who=None), _ping(idle, who=None), rng.choice([_ping, _leave])(3 * idle + rng.randint(0, 9))],
            [(0, 0, 0, 1, "x")], 0)


def _handed_over(rng, idle, longest, repeat):
    # Kind 3. Users: it is the next user on the same device, not the one before or one on another device; in the same
    # second the order of the list counts.
    time = _upto(rng, min(idle - 1, longest, 5))
    return ("an event without a user belongs to the next user, not the one before",
            [_click(0, "a", who=0), _click(time, "b", "x", who=None), _click(time, "c", who=0, device=1),
             _ping(time + idle, who=1)],
            [(0, 0, time, 2, None), (1, time, time, 1, "x")], 0)


def _nobody_after(rng, idle, longest, repeat):
    # Kind 3. Users: with no user after it on the device, an event is left out.
    kind = rng.choice([_click(0, "b", "x", who=None), _ping(0, who=None), _leave(0, who=None)])
    return ("an event with no user after it is left out", [_click(0, "a"), kind], [(0, 0, 0, 1, None)], 1)


VISITS = [_idle_reached, _idle_not_reached, _ping_keeps, _ping_no_end, _late_ping, _longest_reached, _longest_leave,
          _after_leave, _second_leave, _other_source, _late_source, _repeat_removed, _repeat_not_latest, _repeat_leave,
          _repeat_kept, _other_page, _signed_in_later, _handed_over, _nobody_after]


# ---------------------------------------------------------------- tools

def _joined(data, rng, events, visits):
    """The events with the visits added, as far as they fit; and what they add: {user: (rule, sessions)}, users, nobody."""
    names = _Fresh(rng, [event["user"] for event in events + data["events"]])
    devices = _Fresh(rng, [event["device"] for event in events])
    times = [event["time"] for event in events] or [0]
    begins = [min(times), rng.choice(times), rng.choice(times)]
    new, added, users, nobody = list(events), {}, set(), 0
    for reason, steps, sessions, unowned in visits:
        if len(new) + len(steps) > MOST:
            continue
        begin = min(rng.choice(begins), LAST_TIME - max(step[0] for step in steps))
        who, where = [names.name(), names.name()], [devices.name(), devices.name()]
        for time, person, device, kind, page, source in steps:
            new.append(_event(begin + time, where[device], None if person is None else who[person], kind, page, source))
        for person in {session[0] for session in sessions}:
            users.add(who[person])
            added[who[person]] = (reason, [(begin + start, begin + end, clicks, source)
                                           for owner, start, end, clicks, source in sessions if owner == person])
        nobody += unowned
    if not added:
        return None
    return {**data, "events": _mixed(rng, new)}, (added, users, nobody)


def _event(time, device, user, kind, page=None, source=None):
    return {"time": time, "device": device, "user": user, "type": kind, "page": page, "source": source}


class _Fresh:
    """Names that are not in use."""

    def __init__(self, rng, used):
        self.rng, self.used = rng, set(used)

    def name(self):
        while True:
            name = "".join(self.rng.choices(LETTERS, k=self.rng.randint(1, 4)))
            if name not in self.used:
                self.used.add(name)
                return name


def _renaming(rng, names):
    fresh = _Fresh(rng, [])
    return {None: None, **{name: fresh.name() for name in sorted(set(names) - {None})}}


def _mixed(rng, events):
    """In another order, where events with the same time keep theirs."""
    groups = {}
    for event in events:
        groups.setdefault(event["time"], []).append(event)
    turns = {time: iter(group) for time, group in groups.items()}
    return [next(turns[event["time"]]) for event in rng.sample(events, len(events))]


BUILD = {"new visitors": _visitors, "same visits": _same, "all signed out": _signed_out}
COMPARE = {"new visitors": _compare_visitors, "same visits": _compare_same, "all signed out": _compare_signed_out}
