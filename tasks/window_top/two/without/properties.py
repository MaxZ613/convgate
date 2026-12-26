"""Properties of a right answer, from spec.md. Each says its kind (see BRIEF.md) and the rule it rests on."""
import json

BIG = 2**53
MOST_EVENTS = 100


def check(data, output):
    """Why `output` can't be right, or None."""
    # Kind 1, shape and length: "A list of `count` lists."
    if type(output) is not list or len(output) != data["count"]:
        return f"not a list of {data['count']} lists"
    values = {}
    for event in data["events"]:
        values.setdefault(event["key"], []).append(event["value"])
    shown = {}
    for i, pairs in enumerate(output):
        # Kind 1, shape and length: "List `i` holds up to `k` pairs".
        if type(pairs) is not list or len(pairs) > data["k"]:
            return f"window {i}: not a list of at most {data['k']} pairs"
        for pair in pairs:
            # Kind 1, shape: "pairs `[key, total]`", "Totals are integers".
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
                return f"window {i}: {pair!r} is not a [string, integer] pair"
            key, total = pair
            # Kind 1, names that occur in the input: "A key with no event in the window is left out."
            if key not in values:
                return f"window {i}: key {key!r} is not in the input"
            # Kind 1, bounds: "`total` is the sum of `value` over that key's events in the window."
            if not sum(v for v in values[key] if v < 0) <= total <= sum(v for v in values[key] if v > 0):
                return f"window {i}: no events of {key!r} add up to {total}"
            shown.setdefault(key, []).append(total)
        # Kind 1, no repeats: "It holds the keys with the largest totals".
        if len({key for key, _ in pairs}) != len(pairs):
            return f"window {i}: a key appears twice"
        # Kind 1, order: "largest first".
        if any(a[1] < b[1] for a, b in zip(pairs, pairs[1:])):
            return f"window {i}: the totals are not largest first"
    for key, totals in shown.items():
        # Kind 1, bounds: "A key with no event in the window is left out", and the windows don't overlap.
        if len(totals) > len(values[key]):
            return f"key {key!r} is in {len(totals)} windows but has {len(values[key])} events"
    times = [event["t"] for event in data["events"]]
    end = data["start"] + data["count"] * data["width"]
    if times and data["count"] > 1 and data["k"] >= len(values) and data["start"] <= min(times) and max(times) < end:
        # Kind 2, conserved between input and output: the windows cover every event once and `k` cuts no key, so over
        # all windows together a key's totals add up to all its values.
        for key in values:
            if key not in shown or sum(shown[key]) != sum(values[key]):
                return f"the totals of key {key!r} don't add up to its values"
    return None


def changes(data, rng):
    """[(name, changed input)]. A name is a word and, in JSON, what `compare` has to know about the change."""
    other = _mirrored(data) if rng.random() < 0.3 else None
    made = [_added(data, rng), other or _rewritten(data, rng)]
    return [change for change in made if change and _allowed(change[1])]


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    word, _, note = name.partition(" ")
    note = json.loads(note)
    if word == "added":
        return _compare_added(note, data["k"], output, changed_output)
    if word == "mirrored":
        # Kind 3, a new order: each window's events are those of the window as far from the other end, so the lists
        # come in reverse order. "[start + i*width, start + (i+1)*width)".
        expected = output[::-1]
    else:
        # Kind 3, a shift, a scale, a new order and new names. Moving `start` and every `t` alike keeps each event in its
        # window; "`events` is in no particular order"; `total` is a sum, so it scales with the values and stays
        # the same when an event is split into two that add up to it; a new name for a key only renames it.
        expected = [[[note["names"][key], total * note["scale"]] for key, total in pairs] for pairs in output]
    for i, (before, after) in enumerate(zip(expected, changed_output)):
        if reason := _differ(before, after, data["k"]):
            return f"{word}, window {i}: {reason}"
    return None


def _differ(before, after, k):
    """Why two lists for the same events can't both be right. "When a tie crosses the cut at `k`, any may be kept"."""
    if [total for _, total in before] != [total for _, total in after]:
        return f"totals {[total for _, total in after]}, expected {[total for _, total in before]}"
    cut = before[-1][1] if len(before) == k else None
    sure = [{(key, total) for key, total in pairs if cut is None or total > cut} for pairs in (before, after)]
    return None if sure[0] == sure[1] else f"keys {after}, expected {before}"


def _allowed(data):
    """Whether the numbers and the number of events stay within "Sizes"."""
    values = [event["value"] for event in data["events"]]
    return (
        len(data["events"]) <= MOST_EVENTS
        and data["k"] < BIG
        and abs(data["start"]) < BIG
        and data["start"] + data["count"] * data["width"] < BIG
        and all(abs(event["t"]) < BIG and abs(event["value"]) < BIG for event in data["events"])
        and sum(v for v in values if v > 0) < BIG
        and -sum(v for v in values if v < 0) < BIG
    )


def _added(data, rng):
    """Events of new keys, at places whose window the spec states, and a `k` that leaves room for every key."""
    start, width, count = data["start"], data["width"], data["count"]
    end = start + count * width
    taken = {event["key"] for event in data["events"]}
    names = [name for name in (f"n{i}" for i in range(MOST_EVENTS + 20)) if name not in taken]
    rng.shuffle(names)
    room = MOST_EVENTS - len(data["events"])
    added, effect = [], {}

    def put(places, windows):
        """One new key: its (t, value) events and its {window: total}."""
        if len(added) + len(places) <= room and all(abs(t) < BIG for t, _ in places):
            name = names.pop()
            added.extend({"t": t, "key": name, "value": value} for t, value in places)
            effect[name] = windows

    def value():
        return rng.choice((-1, 1, 1)) * rng.randint(1, 9)

    inner = list(range(1, count))
    for edge in [0, count, *rng.sample(inner, min(3, len(inner)))]:
        before, after = value(), value()
        put(
            [(start + edge * width - 1, before), (start + edge * width, after)],
            {str(i): total for i, total in ((edge - 1, before), (edge, after)) if 0 <= i < count},
        )
    window = rng.randrange(count)
    first = start + window * width
    amount = rng.randint(1, 9)
    put([(first + rng.randrange(width), amount), (first + rng.randrange(width), -amount)], {str(window): 0})
    put([(first + rng.randrange(width), -amount)], {str(window): -amount})
    put([(first + rng.randrange(width), amount)] * 2, {str(window): 2 * amount})
    put([(first + rng.randrange(width), 2 * amount)], {str(window): 2 * amount})
    put([(start - rng.randint(1, 2 * width), value())], {})
    put([(end + rng.randint(0, 2 * width), value())], {})
    if not added:
        return None
    events = [dict(event) for event in data["events"]] + added
    rng.shuffle(events)
    return "added " + json.dumps(effect), {**data, "events": events, "k": data["k"] + len(events)}


def _compare_added(effect, k, output, changed_output):
    for i, (before, after) in enumerate(zip(output, changed_output)):
        # Kind 3, items added whose whole effect the spec states: "the start is included, the end is excluded", "`total` is
        # the sum of `value`", "A key whose total is 0 or negative counts like any other key", "Events outside every
        # window are ignored", "A key with no event in the window is left out".
        new = {key: total for key, total in after if key in effect}
        expected = {key: windows[str(i)] for key, windows in effect.items() if str(i) in windows}
        if new != expected:
            return f"added, window {i}: the new keys have {new}, expected {expected}"
        # Kind 3, the same change: new keys leave the other keys' totals alone, and a larger `k` only makes the list longer.
        # "up to `k` pairs", "the keys with the largest totals, largest first".
        rest = [pair for pair in after if pair[0] not in effect]
        if len(before) < k and len(rest) != len(before):
            return f"added, window {i}: {len(rest)} old keys, expected {len(before)}"
        if [total for _, total in rest[:k]] != [total for _, total in before]:
            return f"added, window {i}: old keys {rest[:k]}, expected {before}"
        if any(pair not in rest for pair in before):
            return f"added, window {i}: old keys {rest}, but before {before}"
    return None


def _mirrored(data):
    """Time runs backwards: the first instant of the first window becomes the last instant of the last one."""
    turn = 2 * data["start"] + data["count"] * data["width"] - 1
    changed = {**data, "events": [{**event, "t": turn - event["t"]} for event in data["events"]]}
    return ("mirrored {}", changed) if _allowed(changed) else None


def _rewritten(data, rng):
    """The same events moved in time together with `start`, scaled, reordered, renamed, and some split in two."""
    keys = sorted({event["key"] for event in data["events"]})
    fresh = [f"k{i}" for i in range(len(keys))]
    rng.shuffle(fresh)
    names = dict(zip(keys, fresh))
    events = [dict(event) for event in data["events"]]
    for event in rng.sample(events, min(3, len(events), MOST_EVENTS - len(events))):
        part = rng.randint(min(0, event["value"]), max(0, event["value"]))
        events.append({**event, "value": part})
        event["value"] -= part
    rng.shuffle(events)
    for shift, scale in ((rng.randint(-50, 50) - data["start"], rng.randint(1, 3)), (0, 1)):
        changed = {
            **data,
            "start": data["start"] + shift,
            "events": [
                {"t": event["t"] + shift, "key": names[event["key"]], "value": event["value"] * scale} for event in events
            ],
        }
        if _allowed(changed):
            return "rewritten " + json.dumps({"names": names, "scale": scale}), changed
    return None
