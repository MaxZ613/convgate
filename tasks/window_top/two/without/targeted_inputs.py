"""Targeted inputs: events on and beside window edges, outside the windows, repeated, tied, and with totals of 0 or less."""
KEYS = ("a", "A", "a ", "b", "B", "", "9", "10", "é", "key")


def generate(rng):
    """One input. `rng` is a random.Random."""
    width = rng.choice((1, 2, 3, 4, 5, 7, 7, 10, 10, 13, 24, 60, 3600))
    count = rng.choice((1, 2, 2, 3, 3, 4, 5, 6, rng.randint(7, 50)))
    k = rng.choice((1, 2, 2, 3, 3, 4, 5, 20))
    start = rng.randint(-40, 40)
    if rng.random() < 0.08:
        start = rng.choice((-1, 1)) * rng.randint(2**51, 2**52)
    end = start + count * width
    if rng.random() < 0.02:
        return {"events": [], "start": start, "width": width, "count": count, "k": k}
    size = rng.choice((3, 6, 6, 9, 1000))
    keys = rng.sample(KEYS, rng.randint(3, 6))
    events = []

    def add(t, key=None, value=None):
        event = {
            "t": t,
            "key": rng.choice(keys) if key is None else key,
            "value": rng.randint(-size, size) if value is None else value,
        }
        events.append(event)
        return event

    def inside(i):
        return start + i * width + rng.randrange(width)

    # Both sides of the outer edges and of up to two inner ones.
    outside = rng.random() < 0.8
    for edge in {0, count, rng.randint(0, count), rng.randint(0, count)}:
        for t in (start + edge * width - 1, start + edge * width):
            if start <= t < end or outside:
                add(t, value=rng.choice((-1, 1, 1)) * rng.randint(1, size))
    if outside:
        add(start - rng.randint(1, 2 * width))
        add(end + rng.randint(0, 2 * width))

    # A window with many keys, some of them with several events.
    crowded = rng.randrange(count)
    for key in keys:
        add(inside(crowded), key)
    for _ in range(rng.randint(1, 4)):
        add(inside(crowded))

    # Keys with equal totals, reached by one event and by two.
    tied, value = rng.randrange(count), rng.randint(-size, size)
    one, two = rng.sample(keys, 2)
    add(inside(tied), one, 2 * value)
    twice = add(inside(tied), two, value)
    events.append(dict(twice))

    # A key whose events add up to 0, and a key with a negative total.
    low = rng.randrange(count)
    zero, negative = rng.sample(keys, 2)
    value = rng.randint(0, size)
    add(inside(low), zero, value)
    add(inside(low), zero, -value)
    add(inside(low), negative, -rng.randint(1, size))

    if rng.random() < 0.08:
        for _ in range(rng.randint(10, 100 - len(events))):
            add(rng.randint(start - width, end + width))
    rng.shuffle(events)
    return {"events": events, "start": start, "width": width, "count": count, "k": k}
