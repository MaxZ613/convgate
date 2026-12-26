"""Targeted inputs for click_sessions: a few users with short histories whose times lie on and next to the spec's limits."""
USERS = ["a", "a-b", "a/b", "ab", "a1", "a10", "a2", "b", "null", "z"]
PAGES = ["home", "cart", "help"]
SOURCES = ["mail", "ad", "none"]
LAST = 2_000_000_000


def generate(rng):
    """One input. `rng` is a random.Random."""
    idle, longest, repeat = _limits(rng)
    users = rng.sample(USERS, rng.choice([2, 2, 3, 3, 4]))
    size = rng.choice([6, 8, 10, 12]) if rng.random() < 0.9 else 25
    events = []
    if rng.random() < 0.1:
        idle, longest, users = max(idle, 10), max(longest, 10), users[:2]
        events, users = _pairs(rng, users), []
    for user in users:
        first = rng.choice([0, 0, 0, 1, idle, rng.randint(0, 3 * idle)])
        events += _history(rng, user, first, rng.randint(size // 2, size), idle, longest, repeat)
    events.sort(key=lambda event: event["time"])
    _sign_out(rng, events)
    room = LAST - max(event["time"] for event in events)
    base = rng.choice([0, rng.randint(1, 100_000), rng.randint(0, room), rng.randint(0, room), room])
    for event in events:
        event["time"] += base
    if rng.random() < 0.85:
        events = _mixed(rng, events)
    return {"events": events, "idle": idle, "max_length": longest, "repeat": repeat}


def _limits(rng):
    idle = rng.choice([1, 2, 5, 10, 10, 30, 30, 60, 100, 600, 1800])
    longest = rng.choice([max(1, idle // 2), idle, idle + 1, 2 * idle, 2 * idle + 1, 3 * idle, 3 * idle, 4 * idle, 4 * idle,
                          8 * idle])
    repeat = rng.choice([0, 1, 2, max(1, idle // 4), max(1, idle // 4), idle // 2, idle, idle + 2, 2 * idle])
    return idle, longest, repeat


def _pairs(rng, users):
    """Two clicks of each user, the times between them adding up to an odd number."""
    long = rng.randint(1, 9)
    events = []
    for user, seconds in zip(users, (long, rng.choice([n for n in range(1, 10) if (n + long) % 2]))):
        first = rng.randint(0, 9)
        for time, page in ((first, "home"), (first + seconds, "cart")):
            events.append({"time": time, "device": user + "-pc", "user": user, "type": "click", "page": page,
                           "source": None})
    return events


def _history(rng, user, now, count, idle, longest, repeat):
    devices = ["shared", "shared", user[:10] + "-pc", user[:10] + "-pc", user[:10] + "-tab"]
    begun = latest = clicked = now
    page, events = rng.choice(PAGES), []
    for number in range(count):
        if number:
            near = latest + rng.randint(0, max(1, idle - 1))
            options = [now, now + 1, near, near, near, latest + idle - 1, latest + idle, latest + idle + 1,
                       begun + longest, begun + longest, begun + longest + 1, clicked + repeat, clicked + repeat,
                       clicked + repeat + 1]
            now = rng.choice([time for time in options if time >= now])
        kind = rng.choices(["click", "ping", "leave"], [68, 20, 12])[0]
        source = None
        if now - latest >= idle or now - begun > longest:
            begun = now
        if kind == "click":
            page = page if rng.random() < 0.4 else rng.choice(PAGES)
            source = rng.choice(SOURCES) if rng.random() < 0.4 else None
            if now - clicked > repeat or not events or rng.random() < 0.3:
                clicked = now
        latest = now
        events.append({"time": now, "device": rng.choice(devices), "user": user, "type": kind,
                       "page": page if kind == "click" else None, "source": source})
    return events


def _sign_out(rng, events):
    """Takes the user off some events, mostly where the next one on the device is the same user's."""
    following = {}
    for event in reversed(events):
        device, user = event["device"], event["user"]
        if rng.random() < (0.35 if following.get(device) == user else 0.1):
            event["user"] = None
        following[device] = user


def _mixed(rng, events):
    """The events in a random order, those of the same time still in theirs."""
    order = list(range(len(events)))
    rng.shuffle(order)
    places = {}
    for index in sorted(order):
        places.setdefault(events[index]["time"], []).append(index)
    turn = {time: iter(indexes) for time, indexes in places.items()}
    return [events[next(turn[events[index]["time"]])] for index in order]
