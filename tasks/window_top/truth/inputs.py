"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""

ODD_KEYS = ["", "a", "A", "b", "10", "9", "é", "a b", " a", "a ", "None", "日本"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_edges, _edges, _ties, _outside, _large])(rng)


def _shape(rng):
    # Starts on both sides of 0, so windows end up before, across and after it.
    return {
        "start": rng.randint(-25, 10),
        "width": rng.choice([1, 2, 3, 5, 7, 10]),
        "count": rng.randint(1, 5),
        "k": rng.randint(1, 4),
    }


def _edge(rng, shape):
    """A time on a window's edge or one either side. The last window's end is an edge too."""
    return shape["start"] + rng.randint(0, shape["count"]) * shape["width"] + rng.choice([-1, 0, 0, 1])


def _event(t, key, value):
    return {"t": t, "key": key, "value": value}


def _edges(rng):
    """Events on edges, with small values so zero totals and ties are common."""
    shape = _shape(rng)
    keys = rng.sample(ODD_KEYS, rng.randint(1, 5))
    events = [_event(_edge(rng, shape), rng.choice(keys), rng.randint(-2, 2)) for _ in range(rng.randint(1, 10))]
    return {"events": events, **shape}


def _ties(rng):
    """In one window, a tie across the cut at k, sometimes with better and worse keys around it."""
    shape = _shape(rng)
    low = shape["start"] + rng.randrange(shape["count"]) * shape["width"]
    better = rng.randint(0, shape["k"] - 1)
    tied = shape["k"] - better + rng.randint(1, 2)
    worse = rng.randint(0, 2)
    total = rng.randint(-3, 3)
    totals = [total + rng.randint(1, 3) for _ in range(better)] + [total] * tied
    totals += [total - rng.randint(1, 3) for _ in range(worse)]
    events = []
    for key, total in zip(rng.sample(ODD_KEYS, len(totals)), totals):
        part = rng.randint(-3, 3)  # split in two events, so the tie only shows in the sums
        for value in (part, total - part):
            events.append(_event(low + rng.randrange(shape["width"]), key, value))
    rng.shuffle(events)
    return {"events": events, **shape}


def _outside(rng):
    """No events, or none inside any window."""
    shape = _shape(rng)
    end = shape["start"] + shape["count"] * shape["width"]
    times = [end, end + 1, shape["start"] - 1, shape["start"] - shape["width"], end + shape["width"]]
    events = [_event(rng.choice(times), rng.choice(ODD_KEYS), rng.randint(-5, 5)) for _ in range(rng.randint(0, 3))]
    return {"events": events, **shape}


def _large(rng):
    """Realistic sizes: timestamps in seconds or milliseconds, many events, windows and keys, k above and below."""
    start = rng.choice([-1, 1]) * rng.choice([0, 500, 1_700_000_000, 1_700_000_000_000]) + rng.randint(-50, 50)
    shape = {"start": start, "width": rng.choice([1, 7, 60, 3600]), "count": rng.randint(1, 30),
             "k": rng.choice([1, 3, 10, 100])}
    span = shape["width"] * shape["count"]
    keys = ODD_KEYS + [f"user{n}" for n in range(rng.randint(0, 30))]
    size = rng.choice([5, 1000, 1_000_000_000])
    events = []
    for _ in range(rng.randint(0, 80)):
        t = _edge(rng, shape) if rng.random() < 0.3 else start + rng.randint(-span // 4, span + span // 4)
        events.append(_event(t, rng.choice(keys), rng.randint(-size, size)))
    return {"events": events, **shape}
