"""Inputs aimed at the rules of spec.md: short walks per user whose steps land on and next to every limit."""
USERS = ["ana", "ana-1", "ana/2", "an", "ben", "b2", "7", "ana1"]
DEVICES = ["pc", "phone", "tab-1"]
PAGES = ["home", "cart", "help/2"]
SOURCES = ["mail", "ad", "social"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    limits = _limits(rng)
    base = rng.choice([0, 0, 7, 1000, 86_390, 1_700_000_000])
    large = rng.random() < 0.04
    users = rng.sample(USERS, rng.choice([1, 2, 2, 3, 3, 4]))
    same_page = rng.choice([0.0, 0.0, 0.3, 0.6])
    most_sources = rng.choice([1, 2])
    events = []
    for user in users:
        start = base + rng.choice([0, 0, 0, 1, rng.randint(0, limits["idle"])])
        length = rng.randint(20, 45) if large else rng.randint(3, 10)
        events += _walk(rng, user, start, length, limits, same_page, most_sources)
    events.sort(key=lambda event: event["time"])
    if rng.random() < 0.5:
        _sign_out(rng, events)
    return {"events": _mixed(rng, events), **limits}


def _limits(rng):
    idle = rng.choice([rng.randint(2, 12), rng.randint(10, 60), rng.randint(10, 60), rng.randint(300, 1800)])
    longest = rng.choice([rng.randint(max(1, idle // 2), idle), rng.randint(idle, 3 * idle), rng.randint(idle, 3 * idle)])
    repeat = rng.choice([0, rng.randint(1, max(1, idle // 3)), rng.randint(1, idle), rng.randint(1, idle),
                         rng.randint(idle, 2 * idle)])
    return {"idle": idle, "max_length": longest, "repeat": repeat}


def _walk(rng, user, time, length, limits, same_page, most_sources):
    idle, longest, repeat = limits["idle"], limits["max_length"], limits["repeat"]
    sources = [None, *rng.sample(SOURCES, rng.choice([0, 1, most_sources, most_sources]))]
    page, first, left = rng.choice(PAGES), None, False
    found = []
    for i in range(length):
        kind = rng.choices(["click", "ping", "leave"], [90, 6, 4] if i == 0 else [62, 23, 15])[0]
        if i:
            steps = [0, 0, 1, repeat, repeat + 1, max(0, idle - 1), idle, idle + rng.randint(1, idle),
                     rng.randint(1, idle), rng.randint(1, idle), rng.randint(0, repeat + 1)]
            if first is not None and first + longest >= time:
                to_limit = first + longest - time
                steps += [to_limit] * 3 + [to_limit + 1] * 2 if to_limit < idle else [idle - 1] * 2
            step = rng.choice(steps)
            if first is not None and (step >= idle or time + step - first > longest):
                first = None
            time += step
        if kind == "click":
            if rng.random() >= same_page:
                page = rng.choice([other for other in PAGES if other != page])
            if first is None or left:
                first, left = time, False
        elif kind == "leave":
            left = True
        found.append({
            "time": time, "device": rng.choice(DEVICES), "user": user, "type": kind,
            "page": page if kind == "click" else None, "source": rng.choice(sources) if kind == "click" else None,
        })
    return found


def _sign_out(rng, events):
    """Takes the user off some events: mostly where the next one on the device has the same user, a few anywhere."""
    following = {}
    anywhere = rng.choice([0.0, 0.1, 0.3])
    for event in reversed(events):
        user, device = event["user"], event["device"]
        if rng.random() < (0.6 if following.get(device) == user else anywhere):
            event["user"] = None
        else:
            following[device] = user


def _mixed(rng, events):
    """The events listed in another order; those with the same time mostly keep theirs."""
    if rng.random() < 0.25:
        return events
    places = sorted(rng.sample(range(10 * len(events)), len(events)))
    rng.shuffle(places)
    by_time = {}
    for event, place in zip(events, places):
        by_time.setdefault(event["time"], []).append((place, event))
    listed = []
    for group in by_time.values():
        listed += zip(sorted(place for place, _ in group), (event for _, event in group))
    return [event for _, event in sorted(listed, key=lambda pair: pair[0])]
