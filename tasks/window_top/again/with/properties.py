"""What must hold for every right answer, without a reference answer. Kinds 1, 2 and 3 are those of BRIEF.md."""
BIG = 2**53


def check(data, output):
    """Why `output` can't be right, or None."""
    # Kind 1 (shape). Rule: "A list of `count` lists".
    if type(output) is not list or len(output) != data["count"]:
        return f"not a list of {data['count']} lists"
    names = {event["key"] for event in data["events"]}
    for i, pairs in enumerate(output):
        if type(pairs) is not list:
            return f"window {i}: not a list"
        # Kind 1 (length). Rule: "List `i` holds up to `k` pairs".
        if len(pairs) > data["k"]:
            return f"window {i}: more than k pairs"
        for pair in pairs:
            # Kind 1 (shape). Rules: "pairs `[key, total]`", "Totals are integers".
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
                return f"window {i}: {pair!r} is not a [string, integer] pair"
            # Kind 1 (names that occur in the input). Rule: "A key with no event in the window is left out".
            if pair[0] not in names:
                return f"window {i}: key {pair[0]!r} is not in the input"
        # Kind 1 (no repeats). Rule: one total per key, "the sum of `value` over that key's events in the window".
        if len({key for key, _ in pairs}) != len(pairs):
            return f"window {i}: a key appears twice"
        # Kind 1 (order). Rule: "largest first".
        if any(a[1] < b[1] for a, b in zip(pairs, pairs[1:])):
            return f"window {i}: totals are not largest first"
    # Kind 1 (bound). Rule: "A key with no event in the window is left out", and the windows don't overlap.
    if sum(map(len, output)) > len(data["events"]):
        return "more pairs than events"
    # Kind 2 (conserved between input and output). Rules: `total` is a sum of `value`; "Events outside every window are
    # ignored". Only where `k` can't cut anything, and where the sum spans several windows and keys.
    if data["count"] > 1 and 1 < len(names) <= data["k"]:
        end = data["start"] + data["count"] * data["width"]
        put_in = sum(event["value"] for event in data["events"] if data["start"] <= event["t"] < end)
        if sum(total for pairs in output for _, total in pairs) != put_in:
            return "the totals of all windows don't add up to the values of the events in them"
    return None


def changes(data, rng):
    """A list of (name, changed input)."""
    made = [_new_keys(data, rng), _same_events(data, rng), _other_range(data, rng), _scaled(data, rng)]
    return [change for change in made if change]


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    kind, _, detail = name.partition(": ")
    return COMPARE[kind](detail, data, output, changed, changed_output)


# Kind 3 (items added whose whole effect the spec states). Rules: "the start is included, the end is excluded"; `total` is
# the sum over the key's events in the window; "the keys with the largest totals, largest first"; "up to `k`"; "A key with
# no event in the window is left out"; "A key whose total is 0 or negative counts like any other key".
# Some windows each get one key that is new to the input, on the first or last time of the window or both. The new pair
# takes its place in that window's list, the pairs already there stay, and the last one goes if there is no room. Every other
# list stays as it was.
def _new_keys(data, rng):
    room = min(data["count"], (100 - len(data["events"])) // 2)
    if room < 1:
        return None
    windows = sorted(rng.sample(range(data["count"]), room))
    size = 1 + sum(abs(event["value"]) for event in data["events"])
    taken, added = {event["key"] for event in data["events"]}, []
    for i in windows:
        key = _new_name(taken, rng)
        taken.add(key)
        low = data["start"] + i * data["width"]
        last = low + data["width"] - 1
        total = rng.choice([size, size, size + rng.randint(1, 9), -size, 0, rng.randint(-20, 20)])
        style = rng.randrange(4)
        if style == 0:
            parts = [(low, total)]
        elif style == 1:
            parts = [(last, total)]
        elif style == 2:
            parts = [(low, total), (last, total)]
        else:
            part = rng.randint(-20, 20)
            parts = [(low, part), (last, total - part)]
        added += [{"t": t, "key": key, "value": value} for t, value in parts]
    changed = {**data, "events": _copy(data["events"]) + added}
    return ("new keys: " + " ".join(map(str, windows)), changed) if _allowed(changed) else None


def _compare_new_keys(detail, data, output, changed, changed_output):
    new = {}
    for event in changed["events"][len(data["events"]):]:
        new[event["key"]] = new.get(event["key"], 0) + event["value"]
    added = dict(zip(map(int, detail.split()), new.items()))
    for i, (before, after) in enumerate(zip(output, changed_output)):
        if i in added:
            before = sorted([*before, list(added[i])], key=lambda pair: -pair[1])[: data["k"]]
        if problem := _differ(before, after, data["k"]):
            return f"window {i}, after new keys were added on window edges: {problem}"
    return None


# Kind 3 (a shift, a new order, new names, items that must have no effect). Rules: windows are placed relative to `start`;
# "`events` is in no particular order"; `total` is a sum, so an event may be split in two; keys are only names; "Events
# outside every window are ignored". The lists stay the same, with each key under its new name.
def _same_events(data, rng):
    names = _renamed(data)
    events = [{**event, "key": names[event["key"]]} for event in data["events"]]
    for n in rng.sample(range(len(events)), min(len(events), 3, max(0, 96 - len(events)))):
        event = events[n]
        part = rng.choice([event["value"] // 2, rng.randint(min(0, event["value"]), max(0, event["value"]))])
        events.append({**event, "value": event["value"] - part})
        events[n] = {**event, "value": part}
    changed = {**data, "events": events}

    size = 1 + sum(abs(event["value"]) for event in events)
    width, end = data["width"], data["start"] + data["count"] * data["width"]
    times = [end, data["start"] - 1, end + rng.randint(0, 2 * width), data["start"] - rng.randint(1, 2 * width)]
    for t in times:
        key = rng.choice(list(names)) if names and rng.random() < 0.6 else _new_name(set(names), rng)
        value = rng.choice([size, size, -size, 0])
        more = {**changed, "events": [*changed["events"], {"t": t, "key": key, "value": value}]}
        if _allowed(more):
            changed = more
    rng.shuffle(changed["events"])

    far = rng.choice([rng.randint(1, 2 * width + 1), rng.randint(1, 100), rng.randint(1, 10**9)])
    for by in rng.sample([far, -far], 2) + [1, -1]:
        moved = {**changed, "start": data["start"] + by,
                 "events": [{**event, "t": event["t"] + by} for event in changed["events"]]}
        if _allowed(moved):
            return "same events", moved
    return "same events", changed


def _compare_same_events(detail, data, output, changed, changed_output):
    names = _renamed(data)
    for i, (before, after) in enumerate(zip(output, changed_output)):
        if problem := _differ([[names[key], total] for key, total in before], after, data["k"]):
            return f"window {i}, after a shift, a new order, new names and events outside: {problem}"
    return None


# Kind 3 (a shift by whole windows, and another cut). Rules: list `i` covers `[start + i*width, start + (i+1)*width)`; "up to
# `k` pairs", "the keys with the largest totals, largest first". A window that is in both inputs has the same list, up to
# the smaller `k`.
def _other_range(data, rng):
    k = rng.choice([data["k"] + 1, data["k"] + 3, max(1, data["k"] - 1), 1, 50])
    for _ in range(4):
        first = rng.randint(-2, min(2, data["count"] - 1))
        count = rng.randint(max(1, 1 - first), data["count"] - first + 2)
        changed = {**data, "events": _copy(data["events"]), "k": k, "count": count,
                   "start": data["start"] + first * data["width"]}
        if _allowed(changed):
            return "other range", changed
    return None


def _compare_other_range(detail, data, output, changed, changed_output):
    first = (changed["start"] - data["start"]) // data["width"]
    k = min(data["k"], changed["k"])
    for i, after in enumerate(changed_output, first):
        if 0 <= i < len(output):
            if problem := _differ(output[i][:k], after[:k], k):
                return f"window {i}, after start, count and k changed: {problem}"
    return None


# Kind 3 (a scale). Rules: `total` is a sum of `value`; "A key whose total is 0 or negative counts like any other key";
# "largest first". Every total is multiplied by the same number. A negative one turns the order around, so then only a list
# that `k` did not cut is compared, and otherwise only its length.
def _scaled(data, rng):
    by = rng.choice([-1, -1, -1, -2, -3, 2, 7, 10**6, 10**11])
    for factor in (by, -1):
        changed = {**data, "events": [{**event, "value": event["value"] * factor} for event in data["events"]]}
        if data["events"] and _allowed(changed):
            return f"scaled: {factor}", changed
    return None


def _compare_scaled(detail, data, output, changed, changed_output):
    factor = int(detail)
    for i, (before, after) in enumerate(zip(output, changed_output)):
        if len(before) != len(after):
            return f"window {i}, after scaling by {factor}: {len(after)} pairs, not {len(before)}"
        if factor > 0 or len(before) < data["k"]:
            scaled = sorted(([key, total * factor] for key, total in before), key=lambda pair: -pair[1])
            if problem := _differ(scaled, after, data["k"]):
                return f"window {i}, after scaling by {factor}: {problem}"
    return None


COMPARE = {"new keys": _compare_new_keys, "same events": _compare_same_events, "other range": _compare_other_range,
           "scaled": _compare_scaled}


def _differ(expected, found, k):
    """Why two lists for one window, cut at `k`, can't both be right. Rule: tied keys may come in any order, and any of them
    may be kept at the cut."""
    if [total for _, total in expected] != [total for _, total in found]:
        return f"totals {[total for _, total in found]} don't fit {[total for _, total in expected]}"
    cut = expected[-1][1] if len(expected) >= k else None
    sure, also = ({(key, total) for key, total in pairs if cut is None or total > cut} for pairs in (expected, found))
    return f"keys {sorted(also)} don't fit {sorted(sure)}" if sure != also else None


def _renamed(data):
    """Each key takes the name of the next one."""
    names = sorted({event["key"] for event in data["events"]})
    return dict(zip(names, names[1:] + names[:1]))


def _new_name(taken, rng):
    """A key that is not in `taken`, often close to one that is."""
    options = ["", "new", "~"]
    for key in rng.sample(sorted(taken), min(3, len(taken))):
        options += [key + " ", " " + key, key + "0", key.upper(), key.lower()]
    options = [name for name in options if name not in taken]
    if options:
        return rng.choice(options)
    return next(name for n in range(len(taken) + 1) if (name := f"new{n}") not in taken)


def _copy(events):
    return [dict(event) for event in events]


def _allowed(data):
    """Whether the sizes stay within those of the spec."""
    values = [event["value"] for event in data["events"]]
    return (
        len(values) <= 100
        and 1 <= data["count"] <= 50
        and 1 <= data["k"] < BIG
        and -BIG < data["start"]
        and data["start"] + data["count"] * data["width"] < BIG
        and all(-BIG < event["t"] < BIG for event in data["events"])
        and sum(value for value in values if value > 0) < BIG
        and -sum(value for value in values if value < 0) < BIG
    )
