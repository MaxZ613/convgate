"""What must hold for every right answer, without a reference answer.

Kinds: 1 a fact about the output, 2 a conserved total, 3 the known effect of a change to the input.
"""
BIG = 2**53


def check(data, output):
    events, k = data["events"], data["k"]
    keys = {event["key"] for event in events}
    end = data["start"] + data["count"] * data["width"]
    inside = [event["value"] for event in events if data["start"] <= event["t"] < end]

    # Kind 1. "A list of `count` lists."
    if type(output) is not list or len(output) != data["count"]:
        return f"not a list of {data['count']} lists"
    for i, pairs in enumerate(output):
        # Kind 1. "List `i` holds up to `k` pairs `[key, total]`"; "Totals are integers".
        if type(pairs) is not list or len(pairs) > k:
            return f"window {i}: not a list of at most {k} pairs"
        for pair in pairs:
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
                return f"window {i}: {pair!r} is not a [string, integer] pair"
            # Kind 1. A listed key is the key of some event.
            if pair[0] not in keys:
                return f"window {i}: no event has the key {pair[0]!r}"
        # Kind 1. A pair stands for all of a key's events in the window, so no key is there twice.
        if len({key for key, _ in pairs}) != len(pairs):
            return f"window {i}: a key appears twice"
        # Kind 1. "largest first".
        if any(one[1] < two[1] for one, two in zip(pairs, pairs[1:])):
            return f"window {i}: not largest first"
    # Kind 1, a bound. "A key with no event in the window is left out": each pair needs an event of its own.
    if sum(map(len, output)) > len(inside):
        return "more pairs than events in the windows"
    # Kind 2. With no key cut by `k`, the values of the events in the windows are all in the totals, once each.
    # Left out for one key and one window, where it would be the total itself.
    if k >= len(keys) and (len(keys) > 1 or data["count"] > 1):
        listed = sum(total for pairs in output for _, total in pairs)
        if listed != sum(inside):
            return f"the totals add up to {listed}, the values in the windows to {sum(inside)}"
    return None


def changes(data, rng):
    made = [("moved", _moved(data, rng)), ("outside", _outside(data, rng)), ("new keys", _new_keys(data, rng))]
    return [(name, changed) for name, changed in made if changed]


def compare(name, data, output, changed, changed_output):
    k = min(data["k"], changed["k"])
    expected = output
    if name == "moved":
        # Kind 3. Windows are placed from `start`, so moving `start` and every `t` alike changes nothing. "`events` is in no
        # particular order". Renamed keys are renamed in the output. A total is a sum over events, so it doubles when every
        # event is there twice. Another `k` only moves the cut.
        names = _new_names(data)
        times = len(changed["events"]) // len(data["events"]) if data["events"] else 1
        expected = [[[names[key], total * times] for key, total in pairs] for pairs in output]
    elif name == "new keys":
        # Kind 3. "the start is included, the end is excluded", "`total` is the sum", "A key whose total is 0 or negative counts
        # like any other key": each new key joins the list of its own window with the total it was given, and the
        # list is still cut at `k`. Other lists stay.
        prefix, expected = _prefix(data), [list(pairs) for pairs in output]
        added = {}
        for event in changed["events"]:
            if event["key"].startswith(prefix):
                added[event["key"]] = added.get(event["key"], 0) + event["value"]
        for key, total in added.items():
            expected[int(key.rsplit(" ", 1)[1])].append([key, total])
        expected = [sorted(pairs, key=lambda pair: -pair[1]) for pairs in expected]
    # For "outside", kind 3. "Events outside every window are ignored": the output stays.
    for i, (one, two) in enumerate(zip(expected, changed_output)):
        if not _agree(one[:k], two[:k], k):
            return f"{name}, window {i}: {two[:k]} does not follow from {output[i]}"
    return None


def _agree(one, two, k):
    """Equal, but for the order of ties and for which keys of a tie at the cut are kept."""
    if [total for _, total in one] != [total for _, total in two]:
        return False
    cut = one[-1][1] if len(one) == k else None
    return ({(key, total) for key, total in one if total != cut} == {(key, total) for key, total in two if total != cut})


def _moved(data, rng):
    events, start, width = data["events"], data["start"], data["width"]
    times = [event["t"] for event in events] + [start, start + data["count"] * width]
    least, most = 1 - BIG - min(times), BIG - 1 - max(times)
    wanted = [rng.randint(-60, 60) - start, -rng.randint(0, data["count"] * width) - start, rng.randint(-1000, 1000),
              rng.choice([least, most])]
    by = rng.choice(wanted[:3] * 3 + wanted[3:])
    if by % width == 0:
        by += 1 if by < most else -1
    if not least <= by <= most:
        by = 0
    names = _new_names(data)
    copies = 2 if 2 * len(events) <= 100 and _room(data) > _size(data) else 1
    moved = [{"t": e["t"] + by, "key": names[e["key"]], "value": e["value"]} for e in events for _ in range(copies)]
    rng.shuffle(moved)
    k = data["k"]
    if k < len(names):
        k = len(names) + 1
    elif names and rng.random() < 0.5:
        k = rng.randint(1, len(names))
    return {**data, "events": moved, "start": start + by, "k": k}


def _outside(data, rng):
    start, end, span = data["start"], data["start"] + data["count"] * data["width"], 3 * data["width"]
    large = _size(data) + 1
    if len(data["events"]) > 96 or 4 * large >= _room(data):
        return None
    new = _prefix(data)
    old = [rng.choice(data["events"])["key"] if data["events"] else new for _ in range(2)]
    places = [(start - 1, old[0]), (end, old[1]), (start - rng.randint(1, span), new), (end + rng.randint(0, span), new)]
    added = [{"t": t, "key": key, "value": large} for t, key in places if abs(t) < BIG]
    return _with(data, added, rng) if added else None


def _new_keys(data, rng):
    count, width, prefix = data["count"], data["width"], _prefix(data)
    windows = list(dict.fromkeys([rng.randrange(count), count - 1, 0]))[: (100 - len(data["events"])) // 4]
    large = _size(data) + 1
    if not windows or 3 * large + 100 >= _room(data):
        return None
    added = []
    for i in windows:
        first = data["start"] + i * width
        last, some = first + width - 1, rng.randint(1, 9)
        for t, key, value in ((first, "top", large), (last, "low", -large), (first, "nil", some), (last, "nil", -some)):
            added.append({"t": t, "key": f"{prefix} {key} {i}", "value": value})
    return _with(data, added, rng)


def _with(data, added, rng):
    events = data["events"] + added
    rng.shuffle(events)
    return {**data, "events": events}


def _size(data):
    return sum(abs(event["value"]) for event in data["events"])


def _room(data):
    """How much value can be added, of either sign."""
    return BIG - 1 - _size(data)


def _new_names(data):
    """{key: new key}, in the opposite alphabetical order."""
    keys = sorted({event["key"] for event in data["events"]}, reverse=True)
    return {key: f"key{n:03}" for n, key in enumerate(keys)}


def _prefix(data):
    """Text that no key of the input starts with."""
    prefix = "new"
    while any(event["key"].startswith(prefix) for event in data["events"]):
        prefix += "+"
    return prefix
