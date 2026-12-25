"""Inputs for window_top: events on and next to window edges, few keys, ties, totals of 0 or less, a small k."""

KEYS = ["a", "b", "B", "ab", "10", "9", "", "é", "zz", "a b"]


def generate(rng):
    width = rng.choice([1, 2, 3, 5, 7, 10, 10, 25, 60, 3600])
    count = rng.choice([1, 2, 2, 3, 3, 4, 5, 6])
    start = rng.randint(-60, 60)
    if rng.random() < 0.1:
        start += rng.choice([-1, 1]) * 2**52
    end = start + count * width
    keys = rng.sample(KEYS, rng.randint(2, 6))
    big = 2**45 if rng.random() < 0.1 else 1

    def time():
        kind = rng.random()
        if kind < 0.45:  # on an edge or in the last second before it; the first and last edge included
            return start + rng.randint(0, count) * width - rng.choice([0, 0, 1])
        if kind < 0.55:
            return rng.choice([start - rng.randint(1, 2 * width), end + rng.randint(0, 2 * width)])
        return rng.randrange(start, end)

    events = []
    for _ in range(rng.choice([0, 10, 12, 14, 18, 18, 24, 24, 30])):
        t, key, value = time(), rng.choice(keys), rng.choice([-7, -3, -2, -1, 0, 1, 1, 2, 2, 3, 4, 9]) * big
        events.append({"t": t, "key": key, "value": value})
        if rng.random() < 0.12:  # a total of 0, or the same event twice
            events.append({"t": t, "key": key, "value": rng.choice([-value, value])})
    rng.shuffle(events)
    k = rng.choice([1, 2, 2, 2, 3, 3, 4, 10])
    return {"events": events, "start": start, "width": width, "count": count, "k": k}
