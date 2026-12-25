"""Truth inputs: mostly few events and close to the boundaries. No grader sees them."""

LAST = 2_000_000_000


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _limits, _limits, _signs, _unsigned, _repeats, _repeats, _extreme])(rng)


def _event(time, kind="click", user="u", page="home", source=None, device="d"):
    click = kind == "click"
    return {"time": time, "device": device, "user": user, "type": kind,
            "page": page if click else None, "source": source if click else None}


def _input(rng, events, idle, max_length, repeat):
    rng.shuffle(events)
    return {"events": events, "idle": idle, "max_length": max_length, "repeat": repeat}


def _kind(rng):
    return rng.choice(["click"] * 7 + ["ping"] * 2 + ["leave"])


def _mixed(rng):
    """A bit of everything, with small numbers, so that limits are often met exactly."""
    start, span = rng.choice([0, 1000]), rng.randint(3, 40)
    events = [
        _event(start + rng.randint(0, span), _kind(rng), rng.choice(["ana", "ana", "ben", "ana-2", None]),
               rng.choice(["home", "cart", "help"]), rng.choice([None, None, None, "ad", "mail"]), rng.choice("de"))
        for _ in range(rng.randint(0, 18))
    ]
    return _input(rng, events, rng.randint(2, 10), rng.randint(5, 25), rng.choice([0, 1, 2, 4]))


def _limits(rng):
    """One user whose events come about `idle` after each other, and about `max_length` after the first click."""
    idle, steps = rng.randint(3, 8), rng.randint(1, 5)
    max_length = max(1, idle * steps + rng.randint(-steps, 2))
    time = first = rng.randint(0, 100)
    events = [_event(time, page="p0")]
    for n in range(1, rng.randint(3, 12)):
        time += rng.choice([idle, idle - 1, idle - 1, idle - 2, rng.randint(0, idle)])
        if rng.random() < 0.15:
            time = max(time, first + max_length + rng.choice([0, 0, 1]))
        events.append(_event(time, _kind(rng), page=f"p{n}", source=rng.choice([None] * 6 + ["ad", "mail"])))
    return _input(rng, events, idle, max_length, rng.randint(0, 2))


def _signs(rng):
    """One user with as many pings and leaves as clicks, most of them just within `idle` of each other."""
    idle, time, events = rng.randint(2, 6), 0, []
    for n in range(rng.randint(3, 12)):
        events.append(_event(time, rng.choice(["click", "click", "ping", "ping", "leave"]), page=f"p{n}"))
        time += rng.choice([0, 1, idle - 1, idle - 1, idle])
    return _input(rng, events, idle, rng.randint(10, 60), 0)


def _unsigned(rng):
    """Two devices that change hands, with many events before or after anyone signs in."""
    events = []
    for n in range(rng.randint(2, 12)):
        user = rng.choice([None, None, None, "ana", "ben"])
        events.append(_event(rng.randint(0, 30), _kind(rng), user, rng.choice(["a", "b", "c"]), None, rng.choice("de")))
    return _input(rng, events, rng.randint(3, 40), rng.randint(5, 60), rng.randint(0, 3))


def _repeats(rng):
    """Runs of clicks on the same page, about `repeat` apart, with pings, leaves and sources among them."""
    repeat, time, events = rng.randint(1, 5), 0, []
    page = "a"
    for _ in range(rng.randint(2, 12)):
        time += rng.choice([0, 1, repeat - 1, repeat, repeat, repeat + 1])
        page = page if rng.random() < 0.75 else rng.choice("ab")
        source = rng.choice([None, None, None, "ad", "mail"])
        events.append(_event(time, _kind(rng), page=page, source=source, device=rng.choice("de")))
    return _input(rng, events, rng.randint(repeat, repeat + 5), rng.randint(5, 40), repeat)


def _extreme(rng):
    """The biggest sizes and numbers the spec allows, and sometimes no events at all."""
    start = rng.choice([0, LAST - 3_000_000, LAST - 1000])
    span = min(LAST - start, rng.choice([1000, 3_000_000]))
    users = rng.choice([["u"], ["ana", "ben", "a/b", "a-b", "a0", None]])
    events = [
        _event(start + rng.randint(0, span), _kind(rng), rng.choice(users), rng.choice(["home", "x/y", "0"]),
               rng.choice([None, None, None, None, "ad", "mail"]), rng.choice(["d-1", "d-2"]))
        for _ in range(rng.choice([0, 1, 40, 300]))
    ]
    return _input(rng, events, rng.choice([1, 60, 30_000, 1_000_000]), rng.choice([1, 3600, 1_000_000]),
                  rng.choice([0, 10, 1_000_000]))
