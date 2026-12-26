"""What must hold for every right answer. The kinds 1, 2 and 3 are those of BRIEF.md."""
BIG = 2**53
ODD_NAMES = ["", " ", "a", "A", "a ", "b", "B", "0", "00", "None", "\u00e9", "e\u0301", "total", "\u65e5"]


def check(data, output):
    # Kind 1, shape: "A list of `count` lists."
    if type(output) is not list or len(output) != data["count"]:
        return "the output is not a list of `count` lists"
    values = {}
    for event in data["events"]:
        values.setdefault(event["key"], []).append(event["value"])
    listed = {}
    for i, pairs in enumerate(output):
        # Kind 1, shape and length: "List `i` holds up to `k` pairs `[key, total]`."
        if type(pairs) is not list or len(pairs) > data["k"]:
            return f"list {i} is not a list of at most k pairs"
        for pair in pairs:
            if type(pair) is not list or len(pair) != 2:
                return f"list {i} holds something that is not a pair"
            key, total = pair
            # Kind 1, names that occur in the input: "that key's events".
            if type(key) is not str or key not in values:
                return f"list {i} has a key that no event has"
            # Kind 1, shape: "Totals are integers (`1`, not `1.0`)."
            if type(total) is not int:
                return f"list {i} has a total that is not an integer"
            # Kind 1, bounds: a total is a sum over some of the key's events.
            if not sum(v for v in values[key] if v < 0) <= total <= sum(v for v in values[key] if v > 0):
                return f"list {i} has a total that no choice of the key's events can reach"
            listed[key] = listed.get(key, 0) + 1
        # Kind 1, no repeats: `total` is over all of that key's events in the window, so a key has one pair.
        if len({key for key, _ in pairs}) != len(pairs):
            return f"list {i} repeats a key"
        # Kind 1, order: "largest first".
        if any(a[1] < b[1] for a, b in zip(pairs, pairs[1:])):
            return f"list {i} is not ordered by total, largest first"
    # Kind 1, bound: "A key with no event in the window is left out", and an event is in at most one window.
    for key, times in listed.items():
        if times > len(values[key]):
            return f"key {key!r} is in more lists than it has events"
    # Kind 2, conserved between input and output: if k cuts nothing off, all totals together are the values of all events
    # that are not "outside every window".
    if data["k"] >= len(values) and sum(map(len, output)) >= 2:
        end = data["start"] + data["count"] * data["width"]
        inside = sum(event["value"] for event in data["events"] if data["start"] <= event["t"] < end)
        if sum(total for pairs in output for _, total in pairs) != inside:
            return "the totals of all lists do not add up to the values of the events inside the windows"
    return None


def changes(data, rng):
    made = [("new top keys", _new_top_keys(data, rng)),
            ("larger k and new low keys", _new_low_keys(data, rng)),
            ("moved, renamed and reordered", _moved(data, rng))]
    return [(name, changed) for name, changed in made if changed]


def compare(name, data, output, changed, changed_output):
    if name == "new top keys":
        # Kind 3, items added whose whole effect the spec states: a window's start is included and its end excluded, events
        # outside every window are ignored, and the largest totals come first. The new totals are above all old ones.
        twice, once = _fresh_names(data, 2)
        added = [event for event in changed["events"] if event["key"] == once]
        value = {event["key"]: event["value"] for event in changed["events"]}
        for i in range(data["count"]):
            before, cap = output[i], data["k"]
            if any(event["t"] == _last(data, i) for event in added):
                new = sorted([[twice, 2 * value[twice]], [once, value[once]]], key=lambda pair: -pair[1])
                before, cap = new + before, cap + 2
            if reason := _differ(before, cap, changed_output[i], changed["k"]):
                return f"list {i}, after adding new keys with the largest totals: {reason}"
    elif name == "larger k and new low keys":
        # Kind 3, a larger k: "up to `k` pairs" with "the largest totals", so the old list is the top of the new one.
        # Items added whose whole effect the spec states: "A key whose total is 0 or negative counts like any other key."
        pair_key, zero_key, low_key = _fresh_names(data, 3)
        lows = {event["t"]: event["value"] for event in changed["events"] if event["key"] == low_key}
        for i in range(data["count"]):
            new = {key: total for key, total in changed_output[i] if key in (pair_key, zero_key, low_key)}
            low = lows.get(_last(data, i))
            if new != ({} if low is None else {pair_key: 0, zero_key: 0, low_key: low}):
                return f"list {i} does not show the added keys with totals 0, 0 and below 0 where they were added"
            rest = [pair for pair in changed_output[i] if pair[0] not in new]
            if reason := _differ(rest, changed["k"], output[i], data["k"]):
                return f"list {i}, against the same window with a larger k: {reason}"
    elif name == "moved, renamed and reordered":
        # Kind 3, a shift, new names and a new order: windows are counted from `start`, a key is only a name, and `events`
        # is "in no particular order".
        old, new = ({event["key"] for event in d["events"]} for d in (data, changed))
        renamed = dict(zip(sorted(old), sorted(new, reverse=True)))
        for i in range(data["count"]):
            before = [[renamed[key], total] for key, total in output[i]]
            if reason := _differ(before, data["k"], changed_output[i], changed["k"]):
                return f"list {i}, after moving all times, renaming keys and reordering events: {reason}"
    return None


def _differ(a, a_cap, b, b_cap):
    """Why `a` and `b` can't be the same ranking cut at `a_cap` and at `b_cap`, or None. Tied keys may differ at a cut."""
    cap = min(a_cap, b_cap)
    if min(len(a), cap) != min(len(b), cap):
        return "the number of keys does not fit"
    if any(x[1] != y[1] for x, y in zip(a, b)):
        return "the totals differ"
    for one, one_cap, other in ((a, a_cap, b), (b, b_cap, a)):
        shown = {key: total for key, total in one}
        for key, total in other:
            if key in shown and shown[key] != total:
                return f"key {key!r} has another total"
            # A key may be missing from `one` only if the cut of `one` falls at or above its total.
            if key not in shown and (len(one) < one_cap or total > one[-1][1]):
                return f"key {key!r} is missing"
    return None


def _new_top_keys(data, rng):
    twice, once = _fresh_names(data, 2)
    size = 1 + sum(abs(event["value"]) for event in data["events"])
    factor = rng.choice([1, 2, 3])
    windows = _some_windows(data, rng, 3, 2, (2 + factor) * size, 3 * size)
    if not windows:
        return None
    new = []
    for i in windows:
        new += [_event(_first(data, i), twice, size), _event(_first(data, i), twice, size),
                _event(_last(data, i), once, factor * size)]
    new.append(_event(_first(data, data["count"]), twice, size))
    if data["start"] - 1 > -BIG:
        new.append(_event(data["start"] - 1, twice, size))
    return _with_events(data, new, rng)


def _new_low_keys(data, rng):
    pair_key, zero_key, low_key = _fresh_names(data, 3)
    size = rng.randint(1, 9)
    new = []
    for i in _some_windows(data, rng, 4, 0, 2 * size, sum(abs(event["value"]) for event in data["events"])):
        sign = rng.choice([-1, 1])
        new += [_event(_first(data, i), pair_key, sign * size), _event(_last(data, i), pair_key, -sign * size),
                _event(_first(data, i), zero_key, 0), _event(_last(data, i), low_key, -size)]
    changed = _with_events(data, new, rng)
    keys = len({event["key"] for event in changed["events"]})
    changed["k"] = max(data["k"], keys) + rng.choice([0, 1, 5])
    if changed["k"] >= BIG:
        changed["k"] = data["k"]
        return None if data["k"] < keys else changed
    return changed


def _moved(data, rng):
    times = [event["t"] for event in data["events"]]
    aim = rng.choice([data["start"], *times]) if rng.random() < 0.5 else data["start"] + rng.randint(-500, 500)
    lowest = 1 - BIG - min([data["start"], *times])
    highest = BIG - 1 - max([_first(data, data["count"]), *times])
    by = max(lowest, min(highest, -aim))
    old = sorted({event["key"] for event in data["events"]})
    names = ODD_NAMES + [f"key {i}" for i in range(len(old))]
    renamed = dict(zip(old, sorted(rng.sample(names, len(old)), reverse=True)))
    changed = _with_events(data, [], rng)
    changed["start"] += by
    changed["events"] = [_event(e["t"] + by, renamed[e["key"]], e["value"]) for e in changed["events"]]
    return changed


def _some_windows(data, rng, events_each, events_more, value_each, value_used):
    """As many windows as there is room for, by the spec's limits on events and sums."""
    room = min((100 - len(data["events"]) - events_more) // events_each, (BIG - 1 - value_used) // value_each)
    return rng.sample(range(data["count"]), max(0, min(data["count"], room)))


def _with_events(data, new, rng):
    events = [dict(event) for event in data["events"]] + new
    rng.shuffle(events)
    return {**data, "events": events}


def _event(t, key, value):
    return {"t": t, "key": key, "value": value}


def _first(data, i):
    return data["start"] + i * data["width"]


def _last(data, i):
    return data["start"] + (i + 1) * data["width"] - 1


def _fresh_names(data, n):
    used = {event["key"] for event in data["events"]}
    return [name for name in (f"new {i}" for i in range(len(used) + n)) if name not in used][:n]
