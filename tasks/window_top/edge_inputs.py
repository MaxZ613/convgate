"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges:
- an event at the start of the first window, and one second before it
- an event at the end of the last window, and one second before it
- an event on the bound between two windows, and one second before it
- the same key on both sides of such a bound
- no events at all
- a window without events before a window with some
- a key whose total is 0: a single 0, or values that cancel
- a window in which no total is above 0
- a key with a negative total that still makes the list
- a tie that crosses the cut at k
- a tie between two keys that are both kept
- exactly k keys in a window, and exactly k + 1
- k = 1, and k far above the number of keys
- width 1
- one window
- a negative start with windows on both sides of 0
- two equal events, which both count
- totals near 2^53 that differ by 1
- the largest sizes: 50 windows, or 100 events, or width 3600
- keys that are empty, or differ only in case or a space
"""
KEYS = ["a", "b", "c", "d", "e", "f", "g", "h"]
ODD_KEYS = ["", "A", "a", " a", "a ", "b", "B", "10"]
SHAPES = ["empty", "zero", "none above 0", "tie at cut", "tie kept", "k keys", "k + 1 keys", "plain"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    width = rng.choice([1, 1, 2, 7, 10, 60, 3600])
    count = rng.choice([1, 2, 3, 3, 4, 5, 50])
    k = rng.choice([1, 1, 2, 2, 3, 4, 1000])
    start = rng.choice([0, -width, -width * (count // 2), rng.randint(-5000, 5000)])
    keys = rng.choice([KEYS, KEYS, KEYS, ODD_KEYS])
    end = start + width * count
    data = {"events": [], "start": start, "width": width, "count": count, "k": k}
    if rng.random() < 0.05:
        return data

    events = []
    big = rng.random() < 0.1
    for n in sorted(rng.sample(range(count), min(count, 5))):
        first = start + n * width
        for key, total in _totals(rng, rng.choice(SHAPES), min(k, 5), rng.sample(keys, len(keys))):
            events += _split(rng, key, total, first, first + width - 1)
    for t in start - 1, start, end - 1, end:
        if rng.random() < 0.5:
            events.append(_event(t, rng.choice(keys), rng.choice([-3, 1, 2, 50])))
    if count > 1 and rng.random() < 0.5:
        bound, key = start + width * rng.randrange(1, count), rng.choice(keys)
        events += [_event(bound - 1, key, rng.randint(1, 9)), _event(bound, key, rng.randint(1, 9))]
    if events and rng.random() < 0.3:
        events.append(dict(rng.choice(events)))
    if big:
        t = rng.randrange(start, end)
        events += [_event(t, key, 2**51 + n) for n, key in enumerate(rng.sample(keys, 3))]
    if rng.random() < 0.08:
        events += [_event(rng.randint(start - 1, end), rng.choice(keys), rng.randint(-9, 9)) for _ in range(100)]
    data["events"] = events[-100:]
    rng.shuffle(data["events"])
    return data


def _totals(rng, shape, k, keys):
    """Pairs of key and total for one window. `keys` holds 8 keys in random order, and `k` is at most 5."""
    if shape == "empty":
        return []
    if shape == "zero":
        return list(zip(keys, [0, rng.choice([-1, 1, 5])]))
    if shape == "none above 0":
        return list(zip(keys, rng.sample(range(-9, 1), rng.randint(1, k + 1))))
    if shape == "tie at cut":
        above, tied = rng.randint(0, k - 1), rng.choice([-2, 0, 4])
        return list(zip(keys, [*range(9, 9 - above, -1)] + [tied] * (k - above + 1)))
    if shape == "tie kept":
        return list(zip(keys, [6, 6, 2]))
    size = {"k keys": k, "k + 1 keys": k + 1}.get(shape, rng.randint(1, 4))
    return list(zip(keys, rng.sample(range(-4, 30), size)))


def _split(rng, key, total, first, last):
    """One to three events of `key` between `first` and `last` that add up to `total`, often at the very ends."""
    values = [rng.randint(-9, 9) for _ in range(rng.choice([0, 0, 1, 2]))]
    values.append(total - sum(values))
    return [_event(rng.choice([first, last, rng.randint(first, last)]), key, value) for value in values]


def _event(t, key, value):
    return {"t": t, "key": key, "value": value}
