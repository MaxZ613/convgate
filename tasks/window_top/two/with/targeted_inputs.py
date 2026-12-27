"""Inputs with events on, and right beside, the edges of windows."""
BIG = 2**53
KEYS = ["a", "A", "a ", "b", "B", "", "10", "9", "\u00e9", "e", "None", "pear", "Pear", "x y", "zz"]
VALUES = [
    lambda rng: rng.randint(-4, 6),
    lambda rng: rng.randint(-4, 6),
    lambda rng: rng.randint(-9, 1),
    lambda rng: rng.randint(-100, 100),
    lambda rng: rng.choice([-3, 0, 0, 3, 5]),
]


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.03:
        return _input(rng, 0, rng.randint(1, 4))
    if kind < 0.08:
        return _input(rng, rng.randint(50, 100), rng.choice([12, 30, 50]))
    if kind < 0.16:
        return _input(rng, rng.randint(6, 14), rng.randint(2, 4), huge=True)
    return _input(rng, rng.randint(8, 20), rng.choice([1, 2, 3, 3, 4, 5]))


def _input(rng, size, count, huge=False):
    width = rng.choice([1, 2, 3, 5, 7, 10, 10, 24, 60, 3600])
    start = rng.choice([rng.randint(-3 * width, 3 * width), rng.randint(-count * width, 0), rng.randint(-500, 500)])
    if huge:
        start = rng.choice([-1, 1]) * (BIG - rng.randint(400_000, 10**9))
    end = start + count * width
    keys = rng.sample(KEYS, rng.randint(3, 6))
    value = rng.choice(VALUES)
    if huge and rng.random() < 0.6:
        value = lambda rng: rng.choice([-1, 1]) * (BIG // 64 - rng.randint(1, 9))

    # One window may stay empty.
    used = list(range(count))
    if count > 1 and rng.random() < 0.6:
        used.remove(rng.choice(used))

    events = []
    while len(events) < size:
        low = start + rng.choice(used) * width
        place = rng.random()
        if place < 0.3:
            t = low
        elif place < 0.5:
            t = low + width - 1
        elif place < 0.75:
            t = low + rng.randrange(width)
        else:
            t = rng.choice([start - 1, start - 1, end, end, start - rng.randint(1, 3 * width), end + rng.randint(0, 3 * width)])
        event = {"t": t, "key": rng.choice(keys), "value": value(rng)}
        events.append(event)
        extra = rng.random()
        if len(events) < size and extra < 0.12:
            events.append(dict(event))
        elif len(events) < size and extra < 0.2:
            events.append({**event, "value": -event["value"]})
    if events and rng.random() < 0.4:  # a key that is only outside
        events[-1] = {"t": rng.choice([start - 1, end]), "key": "only outside", "value": abs(value(rng)) + 1}
    rng.shuffle(events)
    k = rng.choice([1, 2, 2, 3, 3, 4, len(keys), len(keys) + 2])
    if rng.random() < 0.02:
        k = 10**9
    return {"events": events, "start": start, "width": width, "count": count, "k": k}
