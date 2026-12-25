"""What must hold for any right answer to window_top, without knowing the answer."""

BIG = 2**53
FRESH = "fresh key"


def check(data, output):
    # Kind 1 (shape): a list of `count` lists of up to k [string, integer] pairs.
    if type(output) is not list or len(output) != data["count"]:
        return "not one list per window"
    start, end = data["start"], data["start"] + data["count"] * data["width"]
    inside = [event for event in data["events"] if start <= event["t"] < end]
    names = {event["key"] for event in inside}
    for i, pairs in enumerate(output):
        if type(pairs) is not list or len(pairs) > data["k"]:
            return f"window {i}: not a list of at most k pairs"
        for pair in pairs:
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
                return f"window {i}: not a [string, integer] pair"
            # Kind 1 (names): "events outside every window are ignored", so a listed key has an event in some window.
            if pair[0] not in names:
                return f"window {i}: key {pair[0]!r} has no event in any window"
        # Kind 1 (no repeats): a key has one total per window.
        if len({key for key, _ in pairs}) != len(pairs):
            return f"window {i}: a key appears twice"
        # Kind 1 (order): "largest first".
        if any(a[1] < b[1] for a, b in zip(pairs, pairs[1:])):
            return f"window {i}: not largest first"
    # Kind 1 (bound): "a key with no event in the window is left out", so every pair needs an event of its own.
    shown = sum(map(len, output))
    if shown > len(inside):
        return "more pairs than events in the windows"
    # Kind 2: if no list is cut at k, each event in a window is in exactly one total. Not used for a lone pair, as it
    # would give that pair's total away.
    if shown != 1 and all(len(pairs) < data["k"] for pairs in output):
        if sum(total for pairs in output for _, total in pairs) != sum(event["value"] for event in inside):
            return "the totals don't add up to the values of the events in the windows"
    return None


def changes(data, rng):
    made = [("same", _same(data, rng)), ("fresh", _fresh(data, rng)),
            ("more", data | {"k": data["k"] + rng.randint(1, 5)}), ("wider", _wider(data, rng))]
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def _fits(data):
    values = [event["value"] for event in data["events"]]
    return (len(data["events"]) <= 100 and data["count"] <= 50 and data["width"] <= 3600 and data["k"] < BIG
            and abs(data["start"]) < BIG and data["start"] + data["count"] * data["width"] < BIG
            and all(abs(event["t"]) < BIG for event in data["events"]) and sum(map(abs, values)) < BIG)


def _same(data, rng):
    """Another order, another origin and unit of time, events split in two, and more events outside the windows."""
    stretch = rng.choice([1, 2, 3]) if data["width"] <= 1200 and abs(data["start"]) < 2**50 else 1
    start, move = data["start"], rng.randint(-40, 40)
    events = []
    for event in data["events"]:
        t = start + move + (event["t"] - start) * stretch + rng.randrange(stretch)
        part = rng.randint(-3, 3) if rng.random() < 0.3 else 0
        events.append({"t": t, "key": event["key"], "value": event["value"] - part})
        if part:
            events.append({"t": t, "key": event["key"], "value": part})
    width = data["width"] * stretch
    keys = [event["key"] for event in data["events"]] + [FRESH]
    for t in start + move - 1, start + move + data["count"] * width:
        events.append({"t": t, "key": rng.choice(keys), "value": rng.randint(5, 50)})
    rng.shuffle(events)
    return data | {"events": events, "start": start + move, "width": width}


def _fresh(data, rng):
    """One event of a new key in most windows, in the first or last second."""
    if any(event["key"] == FRESH for event in data["events"]):
        return None
    top = max([abs(event["value"]) for event in data["events"]], default=1)
    events = list(data["events"])
    for i in range(data["count"]):
        if rng.random() < 0.3 and data["count"] > 1:
            continue
        first = data["start"] + i * data["width"]
        events.append({"t": rng.choice([first, first + data["width"] - 1]), "key": FRESH,
                       "value": rng.choice([0, -1, 1, 2, 3 * top + 1, -3 * top - 1])})
    return data | {"events": events}


def _wider(data, rng):
    before = rng.randint(1, 2)
    return data | {"start": data["start"] - before * data["width"], "count": data["count"] + before + rng.randint(1, 2)}


def compare(name, data, output, changed, changed_output):
    k = data["k"]
    if name == "same":
        # Kind 3: the order of the events, a shift of all times, a longer unit of time, one event split into two parts, and
        # events outside every window ("ignored"; the end is excluded) change nothing.
        pairs = zip(output, changed_output)
    elif name == "more":
        # Kind 3: a larger k only makes the lists longer: they begin with the same totals.
        for i, (old, new) in enumerate(zip(output, changed_output)):
            if len(old) < k and len(new) != len(old):
                return f"window {i}: a list that was not full changed with a larger k"
        pairs = zip(output, [new[:k] for new in changed_output])
    elif name == "wider":
        # Kind 3: more windows before and after leave the old windows as they were.
        before = (data["start"] - changed["start"]) // data["width"]
        pairs = zip(output, changed_output[before:])
    elif name == "fresh":
        # Kind 3: an event of a new key in a window (the start is included, the last second too) adds one pair with that
        # value to the window's list, which is then cut at k again. A window without such an event stays as it was.
        added = {(event["t"] - data["start"]) // data["width"]: event["value"]
                 for event in changed["events"][len(data["events"]):]}
        pairs = zip([sorted([*old, [FRESH, added[i]]], key=lambda pair: -pair[1])[:k] if i in added else old
                     for i, old in enumerate(output)], changed_output)
    else:
        return None
    for i, (want, got) in enumerate(pairs):
        if not _agree(want, got, k):
            return f"{name}: window {i} doesn't follow from the answer before the change"
    return None


def _agree(want, got, k):
    """The same list, up to the order of ties and the choice among ties at the cut."""
    if [total for _, total in want] != [total for _, total in got]:
        return False
    cut = want[-1][1] if len(want) == k else None
    return ({tuple(pair) for pair in want if cut is None or pair[1] > cut}
            == {tuple(pair) for pair in got if cut is None or pair[1] > cut})
