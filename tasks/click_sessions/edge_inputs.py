"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- no events, one event
- an event `idle` seconds after the latest event of the session, one second fewer and one more
- an event `max_length` seconds after the first click of a session that is still going, one fewer and one more
- a session that only its pings keep from going idle
- a click on the same page `repeat` seconds after the last kept one, and one second more
- a chain of clicks on one page, each repeated for the one before but not for the last kept one
- a repeated click after a leave; one with another page in between; `repeat` 0 with clicks at the same time
- a click, ping or second leave after a leave; a ping or leave before any click
- a click with another source, the same source or none in a session with a source
- a session whose first click has no source and a later one has
- an event without a user before one with a user on the same device, also at the same time or with others in between
- an event without a user after the last one with a user on its device
- a user on two devices, and a device used by two users
- events of one user at the same time
- sessions of different users with the same start, and of the same user with the same start
- an average that ends in a half; an average of 0; no session with two clicks
- times 0 and 2,000,000,000
"""
USERS = ["ana", "ben", "cleo", "ana-2"]
PAGES = ["home", "cart", "help", "news/1"]
SOURCES = ["mail", "ad"]
LAST = 2_000_000_000


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    idle = rng.choice([1, 2, 10, 30, 30, 60, 1800])
    max_length = max(1, rng.choice([idle // 2, idle, 2 * idle, 2 * idle + 3, 3 * idle, 10 * idle]))
    repeat = rng.choice([0, 0, 1, 2, 5, idle, idle + 5])
    kind = rng.random()
    events = []
    if kind < 0.04:
        pass
    elif kind < 0.08:
        events = [_event(0, "phone", rng.choice(["ana", None]), rng.choice(["click", "ping", "leave"]))]
    else:
        users = rng.sample(USERS, rng.randint(1, 3))
        steps = rng.randint(25, 45) if rng.random() < 0.08 else rng.randint(2, 11)
        for user in users:
            start = rng.choice([0, 0, rng.randint(0, 3 * idle)])
            events += _walk(rng, user, start, steps, idle, max_length, repeat)
        events.sort(key=lambda event: event["time"])
        if rng.random() < 0.6:
            for event in events:
                if rng.random() < 0.3:
                    event["user"] = None
        if rng.random() < 0.8:
            events = _shuffle(rng, events)
    latest = max((event["time"] for event in events), default=0)
    shift = rng.choice([0, LAST - latest, rng.randint(0, 1_000_000), rng.randint(0, 1_000_000)])
    for event in events:
        event["time"] += shift
    return {"events": events, "idle": idle, "max_length": max_length, "repeat": repeat}


def _event(time, device, user, kind, page="home", source=None):
    click = kind == "click"
    return {"time": time, "device": device, "user": user, "type": kind, "page": page if click else None,
            "source": source if click else None}


def _walk(rng, user, start, steps, idle, max_length, repeat):
    """Events of one user, most of them placed on or next to a limit. The bookkeeping only serves to aim."""
    devices = rng.choice([[f"{user}-phone"], [f"{user}-phone", "kiosk"], ["kiosk"]])
    events, time = [], start
    first = latest = kept = page = source = None  # of the open session, and the last click that was kept

    def add(at, kind, new_page=None, new_source=None):
        nonlocal time, first, latest, kept, page, source
        time = max(time, at)
        events.append(_event(time, rng.choice(devices), user, kind, new_page or "home", new_source))
        if kind == "click":
            if new_page == page and time - kept <= repeat:
                return
            kept, page = time, new_page
            over = first is None or time - latest >= idle or time - first > max_length
            if over or (source and new_source and source != new_source):
                first, source = time, None
            latest, source = time, source or new_source
        elif first is not None and time - latest < idle and time - first <= max_length:
            latest = time
            if kind == "leave":
                first = source = None

    if rng.random() < 0.2:
        add(time, rng.choice(["ping", "leave"]))
    for _ in range(steps):
        kind = rng.choices(["click", "ping", "leave"], [70, 18, 12])[0]
        other = rng.choice([name for name in PAGES if name != page])
        new_source = rng.choice([None, None, None, source, *SOURCES])
        near = rng.choice([-1, 0, 0, 1])
        aim = rng.choice(["idle", "idle", "length", "repeat", "repeat", "chain", "same", "step", "step"])
        if aim == "idle" and first is not None:
            add(latest + idle + near, kind, other, new_source)
        elif aim == "length" and first is not None:
            end = first + max_length + near
            for _ in range(4):  # signs of life on the way there
                if end - latest >= idle > 1:
                    add(latest + idle - 1, "ping")
            add(end if end - latest < idle else time + 1, kind, other, new_source)
        elif aim == "repeat" and page is not None:
            if rng.random() < 0.2:
                add(time, rng.choice(["ping", "leave"]))
            add(kept + repeat + rng.choice([0, 0, 1]), "click", page, new_source)
        elif aim == "chain" and page is not None and repeat:
            begin = kept
            add(begin + repeat, "click", page, new_source)
            add(begin + repeat + rng.randint(1, repeat), "click", page, new_source)
        elif aim == "same":
            add(time, kind, other, new_source)
        else:
            add(time + rng.randint(0, max(1, idle // 3)), kind, other, new_source)
    return events


def _shuffle(rng, events):
    """Any order, but events at the same time keep theirs."""
    mixed = rng.sample(events, len(events))
    at_time = {}
    for event in events:
        at_time.setdefault(event["time"], []).append(event)
    return [at_time[event["time"]].pop(0) for event in mixed]
