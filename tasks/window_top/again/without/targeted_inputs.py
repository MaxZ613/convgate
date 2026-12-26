"""Inputs with events on, next to and outside window edges, tied, zero and negative totals, and small and large k."""

NAMES = ["a", "b", "c", "d", "e", "f", "g", "h"]
ODD_NAMES = ["", " ", "a", "A", "a ", "0", "00", "None", "\u00e9", "e\u0301", "total", "\u65e5"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    width = rng.choice([1, 2, 3, 5, 7, 10, 10, 24, 60, 100, 3600])
    count = rng.choice([20, 50]) if large else rng.choice([1, 2, 3, 3, 4, 4, 5, 6])
    names = rng.sample(ODD_NAMES if rng.random() < 0.25 else NAMES, rng.randint(3, 6))
    end = count * width

    # Times are relative to the first window's start until the end.
    events = []
    for i in range(count):
        low = i * width
        kind = rng.choice(["empty", "few", "nonpositive", "mixed", "mixed", "mixed", "mixed"])
        if kind == "empty":
            continue
        if large:
            kind = "few"
        for key in rng.sample(names, rng.randint(1, 2) if kind == "few" else rng.randint(2, len(names))):
            values = _values(rng, kind)
            for value in values:
                t = low + rng.choice([0, 0, width - 1, width - 1, rng.randrange(width)])
                events.append({"t": t, "key": key, "value": value})
            if rng.random() < 0.1:
                events.append(dict(events[-1]))
    for t in (-1, end, -rng.randint(1, width), end + rng.randrange(width), -width - rng.randint(1, 50), end + 5 * width):
        if rng.random() < 0.6:
            events.append({"t": t, "key": rng.choice(names), "value": rng.choice([-40, -3, 2, 9, 40, 70])})
    rng.shuffle(events)
    events = events[:100]

    roll = rng.random()
    if roll < 0.15:
        start = 0
    elif roll < 0.3 and events:
        start = -rng.choice(events)["t"]
    elif roll < 0.4:
        start = rng.choice([-1, 1]) * rng.randint(2**40, 2**52)
    else:
        start = rng.randint(-3 * end - 5, 2 * end + 5)
    scale = rng.choice([10**6, 10**11]) if rng.random() < 0.08 else 1
    for event in events:
        event["t"] += start
        event["value"] *= scale
    k = rng.choice([1, 1, 2, 2, 2, 3, 3, 4, len(names), 10, 10**12 if rng.random() < 0.3 else 5])
    return {"events": events, "start": start, "width": width, "count": count, "k": k}


def _values(rng, kind):
    """The values of one key in one window."""
    if kind == "nonpositive":
        return rng.choice([[0], [-1], [-2], [-2], [3, -3], [-5, 1], [-12]])
    return rng.choice([
        [rng.randint(1, 4)], [rng.randint(1, 4)], [2, 2], [1, 1, 1], [rng.randint(5, 30)],
        [rng.randint(-9, 9), rng.randint(-9, 9)], [20, -18], [4, -4], [0], [-rng.randint(1, 20)],
    ])
