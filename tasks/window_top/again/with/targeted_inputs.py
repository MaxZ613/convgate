"""Inputs aimed at the rules of spec.md: window edges, events outside, the cut at k, ties, zero and negative totals."""

POOLS = (
    ["a", "b", "c", "d", "e", "f", "g"],
    ["b10", "b9", "B9", "a", "A", "z", "Z"],
    ["", " ", "x", "x ", "X", "0", "00"],
    ["\u00e9", "e\u0301", "e", "E", "\u00df", "ss", "None"],
)


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    width = rng.choice([1, 2, 3, 5, 7, 10, 10, 24, 60, rng.randint(2, 100), 3600])
    start = rng.choice([rng.randint(-60, 60), rng.randint(-60, 60), rng.randint(-5 * width, 0), 1_700_000_003])
    if width > 1 and start % width == 0 and rng.random() < 0.85:
        start += rng.randint(1, width - 1)
    count = rng.randint(12, 50) if large else rng.choice([2, 3, 3, 4, 4, 5])
    k = rng.choice([1, 2, 2, 2, 3, 3, 3, 4, 4, 6, rng.choice([7, 100, 2**53 - 1])])
    shown = min(k, 4)
    pool = rng.sample(rng.choice([POOLS[0], *POOLS]), min(7, shown + 3))

    events = []

    def add(t, key, value):
        events.append({"t": t, "key": key, "value": value})

    for i in range(count):
        low, last = start + i * width, start + (i + 1) * width - 1
        kind = rng.choices(["crowded", "sparse", "empty"], [4, 4, 1])[0]
        if kind == "empty" or len(events) > 60:
            continue
        if kind == "crowded":
            keys = rng.sample(pool, rng.randint(min(shown + 1, len(pool)), len(pool)))
        else:
            keys = rng.sample(pool, rng.randint(1, shown))
        totals = [rng.randint(-60, 90) for _ in keys]
        if kind == "sparse":
            totals[0] = rng.choice([0, 0, -rng.randint(1, 60)])
        if len(keys) > 1 and rng.random() < 0.3:
            totals[-1] = totals[-2]
        for key, total in zip(keys, totals):
            style = rng.randrange(5)
            if style == 0:
                add(rng.choice([low, last]), key, total)
            elif style == 1:
                add(rng.randint(low, last), key, total)
            elif style == 2:
                part = rng.randint(-60, 90)
                add(low, key, part)
                add(last, key, total - part)
            elif style == 3:
                t, part = rng.randint(low, last), rng.randint(-40, 40)
                add(t, key, part)
                add(t, key, part)
                add(rng.randint(low, last), key, total - 2 * part)
            else:
                add(rng.choice([low, last]), key, total + 100)
                add(rng.randint(low, last), key, -100)

    end = start + count * width
    for t in (start - 1, end, start - rng.randint(1, 2 * width), end + rng.randint(0, 2 * width)):
        if rng.random() < 0.75:
            add(t, rng.choice(pool), rng.choice([1, 1, 1, -1]) * rng.randint(60, 200))
    rng.shuffle(events)
    return {"events": events, "start": start, "width": width, "count": count, "k": k}
