"""Targeted inputs: small limits, and times that sit on and right beside them, with many events at equal times."""

USERS = ["ana", "a", "a-1", "a/", "a1", "ab", "b", "0", "null", "none", "z-9"]
PAGES = ["home", "cart", "0", "help"]
SOURCES = ["mail", "ad", "null", "0"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    limits = _limits(rng)
    origin = rng.choice([0, 0, rng.randint(1, 50), rng.randint(1_000, 1_900_000_000)])
    shape = rng.random()
    if shape < 0.02:
        events = []
    elif shape < 0.2:
        events = _pairs(rng, limits, origin)
    else:
        events = _crowd(rng, limits, origin, large=shape > 0.96)
    return {"events": _listed(rng, events[:300]), **limits}


def _limits(rng):
    if rng.random() < 0.8:
        idle, longest = rng.randint(2, 12), rng.randint(5, 40)
        repeat = rng.choice([0, 1, rng.randint(1, 8), rng.randint(1, 8), idle, idle + 3])
    else:
        idle, longest = rng.choice([300, 600, 1800]), rng.choice([200, 900, 3600, 14_400])
        repeat = rng.choice([0, 2, 60, idle + 10])
    if rng.random() < 0.05:
        idle = 1
    return {"idle": idle, "max_length": longest, "repeat": repeat}


def _event(time, device, user, kind, page=None, source=None):
    return {"time": time, "device": device, "user": user, "type": kind, "page": page, "source": source}


def _pairs(rng, limits, origin):
    """A few short visits of one or two clicks, so that few lengths make up the average."""
    events = []
    for user in rng.sample(USERS, rng.randint(1, 4)):
        time = origin + rng.choice([0, 0, rng.randint(0, 20)])
        gap = rng.randint(0, min(limits["idle"] - 1, limits["max_length"]))
        events.append(_event(time, "d-" + user, rng.choice([user, None]), "click", "home", rng.choice([None, "ad"])))
        if rng.random() < 0.8:
            events.append(_event(time + gap, "d-" + user, user, "click", "cart"))
        if rng.random() < 0.3:
            events.append(_event(time + gap, "d-" + user, user, rng.choice(["ping", "leave"])))
        if rng.random() < 0.2:
            events.append(_event(time + gap, "d-" + user, None, rng.choice(["ping", "leave"])))
    return events


def _crowd(rng, limits, origin, large):
    users = rng.sample(USERS, rng.randint(2, 4))
    shared = [f"s-{i}" for i in range(2)]
    events = []
    for user in users:
        start = origin + rng.choice([0, 0, rng.randint(0, 3 * limits["idle"])])
        own = ["d-" + user, "e-" + user]
        events += _walk(rng, limits, user, own, shared, start, rng.randint(50, 72) if large else rng.randint(5, 16))
    last = max(event["time"] for event in events)
    for _ in range(rng.choice([0, 1, 3])):  # late events without a user
        device = rng.choice(shared + ["d-" + users[0], "x"])
        kind = rng.choice(["click", "ping", "leave"])
        page = "home" if kind == "click" else None
        events.append(_event(last + rng.randint(0, 5), device, None, kind, page))
    if rng.random() < 0.3:  # an early click whose user shows up much later
        events.append(_event(origin, "far", None, "click", "cart", rng.choice([None, "ad"])))
        events.append(_event(last + 5 * limits["idle"], "far", rng.choice(users), rng.choice(["click", "ping", "leave"])))
        if events[-1]["type"] == "click":
            events[-1]["page"] = "home"
    return events


def _walk(rng, limits, user, own, shared, time, count):
    """The events of one user, each at a time chosen against the limits."""
    idle, longest, repeat = limits["idle"], limits["max_length"], limits["repeat"]
    first = latest = clicked = time
    page, source, left, events = rng.choice(PAGES), None, False, []
    for number in range(count):
        if number:
            times = [time, time + 1, time + rng.randint(0, max(1, idle // 2)), time + rng.randint(0, max(1, idle // 2)),
                     latest + idle - 1, latest + idle - 1, latest + idle, latest + idle + 1,
                     first + longest, first + longest + 1, clicked + repeat, clicked + repeat + 1]
            near = [t for t in times if time <= t <= time + 2 * idle + 2]
            time = rng.choice(near)
        kind = rng.choices(["click", "ping", "leave"], [68, 20, 12])[0]
        device = rng.choice(shared) if rng.random() < 0.15 else rng.choice([own[0], own[0], own[1]])
        named = user if rng.random() < 0.7 else None
        if kind != "click":
            events.append(_event(time, device, named, kind))
            if not left and time - latest < idle and time - first <= longest:
                latest, left = time, kind == "leave"
            continue
        same = rng.random() < 0.45
        page = page if same else rng.choice(PAGES)
        if rng.random() < 0.5:
            source = source if source and rng.random() < 0.5 else rng.choice(SOURCES)
            events.append(_event(time, device, named, "click", page, source))
        else:
            events.append(_event(time, device, named, "click", page))
        if same and time - clicked <= repeat and number:
            continue
        if left or time - latest >= idle or time - first > longest:
            first, left = time, False
        latest = clicked = time
    return events


def _listed(rng, events):
    """In mixed order; mostly, events with the same time keep the order they were made in."""
    mixed = rng.sample(events, len(events))
    if rng.random() < 0.15:
        return mixed
    waiting = {}
    for event in events:
        waiting.setdefault(event["time"], []).append(event)
    turns = {time: iter(group) for time, group in waiting.items()}
    return [next(turns[event["time"]]) for event in mixed]
