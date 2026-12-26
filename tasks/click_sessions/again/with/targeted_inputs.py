"""Inputs in which the limits are met exactly, times are equal, and users share devices and sign in late."""
USERS = ["ana", "ana-2", "ana/b", "ana2", "ben", "cleo", "b", "9lives", "-", "z/z"]
SHARED = ["kiosk", "tv"]
PAGES = ["home", "search", "cart", "help"]
SOURCES = ["mail", "ad", "social"]
LAST = 2_000_000_000


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    size = rng.choices(["empty", "small", "medium", "large"], [1, 22, 67, 10])[0]
    limits = _limits(rng)
    if size == "empty":
        return {"events": [], **limits}
    users = rng.sample(USERS, {"small": rng.randint(1, 2), "medium": rng.randint(3, 5), "large": 6}[size])
    steps = {"small": (2, 7), "medium": (7, 13), "large": (14, 24)}[size]
    begin = rng.choice([0, rng.randint(1, 5000), rng.randint(1, 1_000_000_000)])
    events = []
    for user in users:
        first = begin + rng.choice([0, 0, 0, 1, limits["idle"], rng.randint(0, 2 * limits["max_length"])])
        events += _visits(rng, user, first, rng.randint(*steps), limits)
    if rng.random() < 0.04:
        late = LAST - max(event["time"] for event in events)
        for event in events:
            event["time"] += late
    return {"events": _listed(rng, events), **limits}


def _limits(rng):
    kind = rng.random()
    if kind < 0.05:
        idle, longest = rng.choice([(1, 1), (1, 1_000_000), (1_000_000, 1_000_000), (1_000_000, 50), (2, 3)])
    elif kind < 0.15:
        idle = rng.randint(20, 300)
        longest = rng.randint(max(1, idle // 2), idle)
    else:
        idle = rng.randint(20, 300)
        longest = rng.randint(idle + 1, 4 * idle)
    repeat = rng.choice([0, 1, 2, rng.randint(3, 15), rng.randint(3, 15), rng.randint(3, 15), idle // 2, idle + 5])
    return {"idle": idle, "max_length": longest, "repeat": min(repeat, 1_000_000)}


def _visits(rng, user, time, steps, limits):
    """One user's events in order, on two devices of the user's own and the shared ones."""
    idle, longest, repeat = limits["idle"], limits["max_length"], limits["repeat"]
    own = [f"{user}-{n}" for n in (1, 2)]
    events, page, first, clicked = [], rng.choice(PAGES), time, time
    for step in range(steps):
        kind = rng.choices(["click", "ping", "leave"], [66, 23, 11])[0]
        if step:
            exact = [0, repeat, repeat + 1, idle - 1, idle, idle + 1, clicked + repeat - time, clicked + repeat + 1 - time,
                     clicked + idle - time, first + longest - time, first + longest + 1 - time]
            weights = [14, 5, 5, 11, 7, 4, 7, 9, 5, 9, 6]
            gap = rng.choices([*exact, rng.randint(1, max(1, idle // 2)), rng.randint(idle, 2 * idle)], [*weights, 24, 3])[0]
            gap = max(gap, 0)
            if gap >= idle or time + gap - first > longest or events[-1]["type"] == "leave":
                first = time + gap
            time += gap
        if kind == "click":
            clicked = time
            if rng.random() < 0.5:
                page = rng.choice(PAGES)
        shared = rng.random() < 0.12
        events.append({
            "time": min(time, LAST),
            "device": rng.choice(SHARED if shared else own),
            "user": None if rng.random() < 0.25 else user,
            "type": kind,
            "page": page if kind == "click" else None,
            "source": rng.choice(SOURCES) if kind == "click" and rng.random() < 0.35 else None,
        })
    return events


def _listed(rng, events):
    """The events in a random order, in which those of the same time keep their places among each other."""
    if rng.random() < 0.2:
        return sorted(events, key=lambda event: event["time"])
    times = [event["time"] for event in events]
    rng.shuffle(times)
    waiting = {}
    for event in events:
        waiting.setdefault(event["time"], []).append(event)
    queues = {time: iter(group) for time, group in waiting.items()}
    return [next(queues[time]) for time in times]
