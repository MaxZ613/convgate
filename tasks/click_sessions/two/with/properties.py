"""Properties of a right answer to spec.md. Each one names its kind (1, 2 or 3, see BRIEF.md) and its rule.

"May be the user's" below: the event has that user or none. "Surely kept": see _surely_kept.
"""
LAST_TIME, LARGEST, MOST = 2_000_000_000, 1_000_000, 300
ROW = {"user", "start", "end", "clicks", "source"}


# ---------------------------------------------------------------- facts about one output

def check(data, output):
    return _shape(output) or _order(output) or _average_bounds(output) or _against_input(data, output)


def _whole(value):
    return type(value) is int


def _shape(output):
    # Kind 1. Output: exactly the keys shown, whole numbers, null only where the spec has it.
    if type(output) is not dict or set(output) != {"sessions", "average", "left_out"}:
        return "output: not the keys sessions, average, left_out"
    if type(output["sessions"]) is not list or not _whole(output["left_out"]):
        return "sessions must be a list and left_out a whole number"
    if output["average"] is not None and not _whole(output["average"]):
        return "average must be a whole number or null"
    for row in output["sessions"]:
        if type(row) is not dict or set(row) != ROW:
            return "a session has other keys"
        if not (type(row["user"]) is str and all(_whole(row[key]) for key in ("start", "end", "clicks"))):
            return "a session has a value of the wrong type"
        if row["source"] is not None and type(row["source"]) is not str:
            return "a source must be text or null"
    return None


def _order(output):
    # Kind 1. Output: sorted by start, then by user.
    keys = [(row["start"], row["user"]) for row in output["sessions"]]
    if keys != sorted(keys):
        return "sessions are not sorted by start and user"
    # Kind 1. Sessions: a user has one open session at a time, so the next one doesn't start before the last one's end.
    ends = {}
    for row in output["sessions"]:
        if row["start"] < ends.get(row["user"], 0):
            return "two sessions of a user overlap"
        ends[row["user"]] = row["end"]
    return None


def _average_bounds(output):
    # Kind 1. Average length: there is one only if a session has at least two clicks.
    lengths = [row["end"] - row["start"] for row in output["sessions"] if row["clicks"] >= 2]
    if output["average"] is None:
        return None
    if not lengths:
        return "an average without a session of two clicks"
    # Kind 1. Average length: an average lies between the shortest and the longest.
    if min(lengths) < max(lengths) and not min(lengths) <= output["average"] <= max(lengths):
        return "the average is outside the lengths of the sessions"
    return None


def _against_input(data, output):
    events = _in_order(data["events"])
    # Kind 1. Users: only events without a user can be left out.
    if not 0 <= output["left_out"] <= sum(event["user"] is None for event in events):
        return "left_out is more than the events without a user"
    names = {event["user"] for event in events} - {None}
    rows = {name: [] for name in names}
    for row in output["sessions"]:
        # Kind 1. Users: a session's user occurs in the input.
        if row["user"] not in names:
            return "a session of an unknown user"
        rows[row["user"]].append(row)
    # Kind 2. Sessions: every click counted is a click of the input.
    if sum(row["clicks"] for row in output["sessions"]) > sum(event["type"] == "click" for event in events):
        return "more clicks counted than there are"
    for name in names:
        mine = [event for event in events if event["user"] in (name, None)]
        kept = _surely_kept(events, name, data["repeat"])
        for row in rows[name]:
            if reason := _row(data, row, name, mine, kept):
                return reason
        # Kind 1. Sessions: a click that isn't removed belongs to a session of its user.
        for event in kept:
            if not any(row["start"] <= event["time"] <= row["end"] for row in rows[name]):
                return "a click is in no session"
        # Kind 2. Sessions: the clicks that can't be repeats are all counted.
        if sum(row["clicks"] for row in rows[name]) < len(kept):
            return "clicks are missing from the sessions"
    return None


def _row(data, row, name, mine, kept):
    start, end = row["start"], row["end"]
    within = [event for event in mine if start <= event["time"] <= end]
    clicks = [event for event in within if event["type"] == "click"]
    # Kind 1. Sessions: a session starts at a click and ends at a click or a leave.
    if not any(event["time"] == start for event in clicks):
        return "a session starts where the user has no click"
    if not any(event["time"] == end and event["type"] != "ping" for event in within):
        return "a session ends where the user has no click or leave"
    # Kind 1. Sessions: with one click, only a leave can make the end later than the start.
    if row["clicks"] == 1 and end > start and not any(e["time"] == end and e["type"] == "leave" for e in within):
        return "a session of one click ends later without a leave"
    # Kind 1. Sessions: nothing in a session comes more than max_length after its start.
    if end - start > data["max_length"]:
        return "a session is longer than max_length"
    # Kind 1. Sessions: it holds at least its first click, and no more clicks than there are in that time.
    if not 1 <= row["clicks"] <= len(clicks):
        return "a session has more clicks than the user in that time, or none"
    # Kind 1. Sessions: no `idle` seconds without any event inside a session.
    if any(b["time"] - a["time"] >= data["idle"] for a, b in zip(within, within[1:])):
        return "a session goes on after an idle time"
    # Kind 1. Sessions: nothing in a session follows its leave.
    if any(e["type"] == "leave" and e["user"] == name and start < e["time"] < end for e in within):
        return "a session goes on after a leave"
    # Kind 1. Sessions: the source is one that a click in that time has.
    if row["source"] is not None and all(event["source"] != row["source"] for event in clicks):
        return "a session has a source that none of its clicks has"
    # Kind 1. Sessions: a click with a source is never inside a session with another source or none.
    if any(start < e["time"] < end and e["source"] not in (None, row["source"]) for e in kept):
        return "a click inside a session has another source"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [("nothing", _nothing(data, rng)), ("stretch", _stretch(data, rng)), ("visits", _visits(data, rng))]
    others = [("more pings", _more_pings), ("one source", _one_source)]
    others.insert(0 if rng.random() < 0.35 else 2, ("other limits", _other_limits))
    for name, change in others:
        if changed := change(data, rng):
            made.append((name, changed))
            break
    rng.shuffle(made)
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def compare(name, data, output, changed, changed_output):
    return {
        "nothing": _compare_nothing, "stretch": _compare_stretch, "visits": _compare_visits,
        "one source": _compare_one_source, "more pings": _compare_more_pings, "other limits": _compare_other_limits,
    }[name](data, output, changed, changed_output)


def _fits(data):
    return (len(data["events"]) <= MOST and all(0 <= event["time"] <= LAST_TIME for event in data["events"])
            and 1 <= data["idle"] <= LARGEST and 1 <= data["max_length"] <= LARGEST and 0 <= data["repeat"] <= LARGEST)


def _in_order(events):
    return sorted(events, key=lambda event: event["time"])


def _event(time, device, user, kind, page=None, source=None):
    return {"time": time, "device": device, "user": user, "type": kind, "page": page, "source": source}


def _new_names(taken, stem):
    number = 0
    while True:
        number += 1
        if f"{stem}{number}" not in taken:
            yield f"{stem}{number}"


def _named(events):
    return sorted({event["user"] for event in events} - {None})


def _surely_kept(events, name, repeat):
    """Clicks of the user that can't be repeats: no click that may be the user's is on the page in the `repeat` seconds
    before, or the user's click just before is on another page. `events` are in order."""
    clicks = [event for event in events if event["type"] == "click" and event["user"] in (name, None)]
    found = []
    for i, event in enumerate(clicks):
        if event["user"] is None:
            continue
        near = any(e["page"] == event["page"] and event["time"] - e["time"] <= repeat for e in clicks[:i])
        if not near or (clicks[i - 1]["user"] == name and clicks[i - 1]["page"] != event["page"]):
            found.append(event)
    return found


def _place(events, event):
    return next(i for i, other in enumerate(events) if other is event)


# ---- changes without any effect, several at once

def _nothing(data, rng):
    events = _in_order([dict(event) for event in data["events"]])
    devices = _new_names({event["device"] for event in events}, "new-")
    for edit in (_add_repeats, _add_ignored, _double_signals, _sign_out, _sign_in, _move, _add_left_out):
        if rng.random() < 0.8:
            edited = edit([dict(event) for event in events], data, rng, devices)
            if _fits({**data, "events": edited}):
                events = edited
    return {**data, "events": _relist(events, rng)}


def _compare_nothing(data, output, changed, changed_output):
    # Kind 3. The rules are at the changes below: none of them touches a session or the average.
    if changed_output["sessions"] != output["sessions"]:
        return "the sessions changed, but nothing that counts did"
    if changed_output["average"] != output["average"]:
        return "the average changed, but nothing that counts did"
    # Kind 3. Users: each event added on a device where no user follows is one more left out.
    devices = {event["device"] for event in data["events"]}
    ownerless = sum(event["device"] not in devices and event["user"] is None for event in changed["events"])
    if changed_output["left_out"] != output["left_out"] + ownerless:
        return "left_out did not grow by the events added without a user"
    return None


def _relist(events, rng):
    # Kind 3. Input: the order of the list doesn't matter, except among events with the same time.
    places = list(range(len(events)))
    rng.shuffle(places)
    by_time = {}
    for event, place in zip(events, places):
        by_time.setdefault(event["time"], []).append(place)
    waiting = {time: iter(sorted(group)) for time, group in by_time.items()}
    placed = [(next(waiting[event["time"]]), event) for event in events]
    return [event for _, event in sorted(placed, key=lambda pair: pair[0])]


def _add_repeats(events, data, rng, devices):
    # Kind 3. Repeated clicks: a click on the page of the last kept click, at most `repeat` later, plays no part.
    for name in _named(events):
        for event in _surely_kept(events, name, data["repeat"]):
            if rng.random() < 0.3:
                continue
            at = _place(events, event)
            stop = next((i for i in range(at + 1, len(events))
                         if events[i]["type"] == "click" and events[i]["user"] in (name, None)), len(events))
            latest = event["time"] + data["repeat"]
            if stop < len(events):
                latest = min(latest, events[stop]["time"])
            time = latest if rng.random() < 0.7 else rng.randint(event["time"], latest)
            place = next((i for i in range(at + 1, stop) if events[i]["time"] > time), stop)
            source = rng.choice([None, event["source"], "other"])
            events.insert(place, _event(time, next(devices), name, "click", event["page"], source))
    return events


def _add_ignored(events, data, rng, devices):
    # Kind 3. Sessions: a ping or leave is ignored when no session is open.
    for name in _named(events):
        for _ in range(3):
            places = _closed_places(events, name, data)
            if places:
                place, time = rng.choice(places)
                events.insert(place, _event(time, next(devices), name, rng.choice(["ping", "leave"])))
    return events


def _closed_places(events, name, data):
    """(place, time) where the user can have no open session."""
    mine = [i for i, event in enumerate(events) if event["user"] in (name, None)]
    clicks = [i for i in mine if events[i]["type"] == "click"]
    end = len(events)

    def before(i, time):
        """The place for an event at `time` that comes before event i, or None."""
        if i < end and events[i]["time"] < time:
            return None
        return next((j for j in range(i) if events[j]["time"] > time), i)

    found = []
    # before the user's first click
    if clicks:
        time = max(0, events[clicks[0]]["time"] - _half_idle(data))
        found.append((before(clicks[0], time), time))
    for i, following in zip(mine, [*mine[1:], end]):
        next_click = next((j for j in clicks if j > i), end)
        # after a leave and before the next click
        if events[i]["type"] == "leave" and events[i]["user"] == name:
            time = events[i]["time"] + _half_idle(data)
            if next_click < end:
                time = min(time, events[next_click]["time"])
            found.append((before(next_click, time), time))
        # `idle` seconds after the latest event
        time = events[i]["time"] + data["idle"]
        found.append((before(following, time), time))
        # more than max_length after the latest click, so also after the first one of its session
        if events[i]["type"] == "click":
            time = events[i]["time"] + data["max_length"] + 1
            found.append((before(next_click, time), time))
    return [(place, time) for place, time in found if place is not None]


def _half_idle(data):
    return max(1, data["idle"] // 2)


def _double_signals(events, data, rng, devices):
    # Kind 3. Sessions: a second ping or leave at the same moment moves nothing; nor does a ping at a click that counts.
    kept = {id(event) for name in _named(events) for event in _surely_kept(events, name, data["repeat"])}
    found = []
    for event in events:
        found.append(event)
        if event["user"] is None or rng.random() < 0.6:
            continue
        if event["type"] != "click":
            found.append({**event, "device": next(devices)})
        elif id(event) in kept:
            found.append(_event(event["time"], next(devices), event["user"], "ping"))
    return found


def _next_users(events):
    """For each event the user of the event just after it on its device, or None."""
    following, found = {}, []
    for event in reversed(events):
        found.append(following.get(event["device"]))
        following[event["device"]] = event["user"]
    return found[::-1]


def _sign_out(events, data, rng, devices):
    # Kind 3. Users: an event without a user belongs to the user of the next event on the device.
    for event, following in zip(events, _next_users(events)):
        if event["user"] is not None and event["user"] == following and rng.random() < 0.6:
            event["user"] = None
    return events


def _sign_in(events, data, rng, devices):
    # Kind 3. Users: the same rule, the other way round.
    for event, following in zip(events, _next_users(events)):
        if event["user"] is None and following is not None and rng.random() < 0.3:
            event["user"] = following
    return events


def _move(events, data, rng, devices):
    # Kind 3. Users: events are taken together whatever their device; no event before it waits for this one's user.
    before = {}
    for event in events:
        waiting = event["device"] in before and before[event["device"]] is None
        before[event["device"]] = event["user"]
        if event["user"] is not None and not waiting and rng.random() < 0.6:
            event["device"] = next(devices)
    return events


def _add_left_out(events, data, rng, devices):
    # Kind 3. Users: an event that no user follows on its device is left out of everything.
    for _ in range(rng.randint(1, 2)):
        near = rng.choice(events) if events else _event(5, "", None, "ping")
        kind = rng.choice(["click", "ping", "leave"])
        page = (near["page"] or "home") if kind == "click" else None
        place = _place(events, near) + 1 if events else 0
        events.insert(place, _event(near["time"], next(devices), None, kind, page))
    return events


# ---- stretched time

def _stretch(data, rng):
    # Kind 3. Input: times are whole seconds, and events with the same time are taken in the order listed. So with every
    # time and limit multiplied, events with the same time can be set apart in that order, and each limit moved to
    # between two seconds of the old input, without any effect but the scale.
    events = data["events"]
    if not events:
        return None
    seen, ranks = {}, []
    for event in events:
        ranks.append(seen.get(event["time"], 0))
        seen[event["time"]] = ranks[-1] + 1
    slack, first, start = max(ranks) + 1, min(seen), rng.choice([1, 500])
    for factor in rng.choice([(60, 12), (12, 60)]):
        changed = {
            "events": [{**event, "time": (event["time"] - first) * factor + start + rank}
                       for event, rank in zip(events, ranks)],
            "idle": data["idle"] * factor - slack,
            "max_length": data["max_length"] * factor + slack,
            "repeat": data["repeat"] * factor + slack,
        }
        if factor > 2 * slack and _fits(changed):
            return changed
    return None


def _compare_stretch(data, output, changed, changed_output):
    first = min(event["time"] for event in data["events"])
    start = min(event["time"] for event in changed["events"])
    factor = (changed["idle"] + changed["max_length"]) // (data["idle"] + data["max_length"])
    if changed_output["left_out"] != output["left_out"]:
        return "left_out changed with the scale of time"
    # Kind 3. Sessions: the same ones, on the new scale, and in the same order for each user.
    rows, stretched = {}, {}
    for row in output["sessions"]:
        rows.setdefault(row["user"], []).append(row)
    for row in changed_output["sessions"]:
        back = {key: (row[key] - start) // factor + first for key in ("start", "end")}
        stretched.setdefault(row["user"], []).append({**row, **back})
    if rows != stretched:
        return "other sessions when time is stretched and equal times are set apart as listed"
    # Kind 3. Average length: it follows the scale. The two may differ by what rounding to a whole second can do.
    before = [row["end"] - row["start"] for row in output["sessions"] if row["clicks"] >= 2]
    after = [row["end"] - row["start"] for row in changed_output["sessions"] if row["clicks"] >= 2]
    average, new = output["average"], changed_output["average"]
    if average is None or new is None:
        return None if average is new else "there is an average on one scale only"
    count, apart = len(before), sum(after) - factor * sum(before)
    moved = 2 * (count * (new - factor * average) - apart)  # twice `count` times the old rounding, on the new scale
    if abs(moved) > count * (factor + 1):
        return "the average did not follow the scale of time"
    # Kind 3. Average length: a half is rounded up. On a scale where no rounding is needed, the old one shows.
    if factor % count == 0 and apart % count == 0 and not -count * factor <= moved < count * factor:
        return "the average was not rounded to the nearest second, a half up"
    return None


# ---- added visits

def _visits(data, rng):
    # Kind 3. Sessions: a visit of a new user, or one `idle` seconds and more than `repeat` seconds away from all other
    # events, adds its own session and changes no other. Each visit has devices of its own, and is listed last.
    idle, longest = data["idle"], data["max_length"]
    old = data["events"]
    room = max(idle, data["repeat"] + 1)
    span = min(longest, 3 * idle)
    first = min((event["time"] for event in old), default=0)
    last = max((event["time"] for event in old), default=0)
    shift = max(0, room + span + 1 - first)
    names = _named(old)
    users, devices = _new_names(names, "guest"), _new_names({event["device"] for event in old}, "visit")
    clicks = [event for event in old if event["type"] == "click"]
    events = [{**event, "time": event["time"] + shift} for event in old]
    two_clicks = rng.random() < 0.6
    places = [("guest", None), ("guest", None)]
    if names:
        places += [("early", name) for name in rng.sample(names, min(2, len(names)))] + [("late", rng.choice(names))]
    for where, name in places:
        near = rng.choice(clicks) if clicks else _event(first, "", None, "click", "home")
        steps = _visit(rng, idle, longest, two_clicks)
        if where == "guest":
            name, start = next(users), near["time"] + shift
        elif where == "early":
            start = first + shift - room - steps[-1][0]
        else:
            start = last + shift + room
        device, source = next(devices), rng.choice([None, "mail", "visit"])
        pages, sourced = [near["page"], "a" if near["page"] != "a" else "b"], rng.randrange(2)
        number = 0
        for i, (step, kind) in enumerate(steps):
            # Users: the first event may lack its user if a later one on the device has it.
            user = None if i == 0 and len(steps) > 1 and rng.random() < 0.5 else name
            if kind == "click":
                has_source = number == sourced or (number == 0 and not any(k == "click" for _, k in steps[1:]))
                events.append(_event(start + step, device, user, kind, pages[number], source if has_source else None))
                number += 1
            else:
                events.append(_event(start + step, device, user, kind))
    return {**data, "events": events}


def _visit(rng, idle, longest, two_clicks):
    """[(seconds after the first click, type)]: a click, pings less than `idle` apart, perhaps a click, perhaps a leave."""
    steps, time = [(0, "click")], 0

    def on(kind, step):
        nonlocal time
        if time + step <= longest:
            time += step
            steps.append((time, kind))

    for _ in range(rng.randint(0, 2)):
        on("ping", idle - 1)
    if two_clicks and rng.random() < 0.7:
        on("click", rng.randint(max(0, idle - 2), idle - 1))
    if rng.random() < 0.5:
        on(rng.choice(["leave", "leave", "ping"]), rng.randint(min(1, idle - 1), idle - 1))
    return steps


def _compare_visits(data, output, changed, changed_output):
    old = data["events"]
    shift = changed["events"][0]["time"] - old[0]["time"] if old else 0
    visits = {}
    for event in changed["events"][len(old):]:
        visits.setdefault(event["device"], []).append(event)
    # Kind 3. Sessions: a visit is one session from its first click to its leave, or else its last click. Pings keep it
    # going and don't move its end. Its source is the one its clicks have.
    added = []
    for events in visits.values():
        clicks = [event for event in events if event["type"] == "click"]
        ends = [event["time"] for event in events if event["type"] != "ping"]
        source = next((event["source"] for event in clicks if event["source"]), None)
        added.append({"user": events[-1]["user"], "start": clicks[0]["time"], "end": ends[-1],
                      "clicks": len(clicks), "source": source})
    rows = [{**row, "start": row["start"] + shift, "end": row["end"] + shift} for row in output["sessions"]]
    if _sorted_rows(rows + added) != _sorted_rows(changed_output["sessions"]):
        return "separate visits did not just add their own sessions"
    # Kind 3. Users: the visits have users, so no more events are left out.
    if changed_output["left_out"] != output["left_out"]:
        return "left_out changed with visits that have users"
    # Kind 3. Average length: sessions with one click don't count; the others move the average by their length, as far as
    # the rounding of both averages lets one tell.
    lengths = [row["end"] - row["start"] for row in added if row["clicks"] >= 2]
    average, new = output["average"], changed_output["average"]
    if not lengths:
        return None if new == average else "the average changed with sessions of one click"
    count = sum(row["clicks"] >= 2 for row in output["sessions"])
    if new is None or (average is None and count):
        return "no average, though a session has two clicks"
    total = count + len(lengths)
    if 2 * abs(total * new - count * (average or 0) - sum(lengths)) > count + total:
        return "the average did not move by the lengths of the added sessions"
    return None


def _sorted_rows(rows):
    return sorted(rows, key=lambda row: (row["start"], row["user"], row["end"], row["clicks"], row["source"] or ""))


# ---- one source for all clicks of a user

def _one_source(data, rng):
    # Kind 3. Sessions: only two different sources end a session. If the clicks of a user have at most one, then giving it
    # to all of them, or to none, changes nothing but the source of the user's sessions.
    events = data["events"]
    unknown = any(event["user"] is None and event["type"] == "click" for event in events)
    groups = [[None, *_named(events)]] if unknown else [[name] for name in _named(events)]
    changed = [dict(event) for event in events]
    for group in groups:
        clicks = [event for event in changed if event["user"] in group and event["type"] == "click"]
        sources = {event["source"] for event in clicks} - {None}
        if len(sources) > 1:
            continue
        source = rng.choice([*sources, *sources, None]) if sources else "new"
        for event in clicks:
            event["source"] = source
    return {**data, "events": changed} if changed != events else None


def _compare_one_source(data, output, changed, changed_output):
    given = {}
    for old, new in zip(data["events"], changed["events"]):
        if old != new:
            given[new["user"]] = new["source"]
    if None in given:
        given = dict.fromkeys(_named(data["events"]), given[None])
    # Kind 3. Sessions: the same ones, with the source that all clicks of the user now have.
    rows = [{**row, "source": given.get(row["user"], row["source"])} for row in output["sessions"]]
    if rows != changed_output["sessions"]:
        return "other sessions when all clicks of a user have the same source or none"
    if (output["average"], output["left_out"]) != (changed_output["average"], changed_output["left_out"]):
        return "average or left_out changed with the sources"
    return None


# ---- shorter idle time, filled with pings

def _more_pings(data, rng):
    # Kind 3. Sessions: pings keep a session from going idle. With a shorter `idle` and pings in every gap that was too
    # short to end a session, the same gaps end one as before. Only for inputs without repeats and with all users known.
    events, idle = _in_order(data["events"]), data["idle"]
    if any(event["user"] is None for event in events):
        return None
    pairs = []
    for name in _named(events):
        mine = [event for event in events if event["user"] == name]
        if len(_surely_kept(events, name, data["repeat"])) < sum(event["type"] == "click" for event in mine):
            return None
        pairs += zip(mine, mine[1:])
    longest = max((b["time"] - a["time"] for a, b in pairs if b["time"] - a["time"] < idle), default=0)
    if longest < 2:
        return None
    step, added = longest // 2, []
    for a, b in pairs:
        if step < b["time"] - a["time"] < idle:
            added += [_event(time, a["device"], a["user"], "ping") for time in range(a["time"] + step, b["time"], step)]
    return {**data, "idle": step + 1, "events": data["events"] + added}


def _compare_more_pings(data, output, changed, changed_output):
    # Kind 3. Sessions: the same gaps end a session, and pings don't move its end.
    return None if output == changed_output else "pings did not keep the sessions going"


# ---- other limits for sessions

def _other_limits(data, rng):
    # Kind 2. Repeated clicks: they are removed before the sessions are formed, so what ends a session has no say in it.
    events = [{**event, "source": None} for event in data["events"]]
    if not events:
        return None
    if all(event["user"] is not None for event in events):
        events = [event for event in events if event["type"] == "click" or rng.random() < 0.3]
    span = max(event["time"] for event in data["events"]) - min(event["time"] for event in data["events"])
    idle, longest = rng.choice([(1, 1), (span + 1, span + 1), (span + 1, data["max_length"]), (data["idle"], span + 1)])
    return {**data, "events": events, "idle": idle, "max_length": longest}


def _compare_other_limits(data, output, changed, changed_output):
    # Kind 2. Repeated clicks: each user keeps the same number of clicks in all.
    def totals(rows):
        found = {}
        for row in rows:
            found[row["user"]] = found.get(row["user"], 0) + row["clicks"]
        return found

    if totals(output["sessions"]) != totals(changed_output["sessions"]):
        return "the limits of sessions changed how many clicks are kept"
    # Kind 2. Users: who an event belongs to doesn't depend on the limits either.
    if output["left_out"] != changed_output["left_out"]:
        return "the limits of sessions changed left_out"
    # Kind 3. Sessions: without any source in the input, no session has one.
    if any(row["source"] is not None for row in changed_output["sessions"]):
        return "a source, though no click has one"
    return None
