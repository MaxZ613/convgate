"""A few users on shared devices, each with a chain of events whose gaps sit on or next to idle, repeat and max_length."""


def generate(rng):
    idle = rng.choice([2, 5, 10, 20, 30, 60, rng.randint(1, 100)])
    longest = rng.choice([1, 2, 3, 3, 5, 8]) * idle + rng.choice([0, -1, 1, 3, rng.randint(0, idle)])
    longest = max(1, longest)
    repeat = rng.choice([0, 1, idle // 2, idle // 2, idle - 1, idle, idle + 3, 2 * idle])
    base = rng.choice([0, 1000, 86400 * rng.randint(1, 20000), rng.randint(0, 1_900_000_000)])
    users = rng.sample(["ana", "ana-", "ana1", "b/2", "b-2", "ben", "z", "0"], rng.choice([1, 2, 2, 3, 3, 4]))
    devices = ["d1", "d2", "d3", "d4", "d5"][:rng.choice([1, 2, 3, 4, 5])]
    pages = ["home", "cart", "news", "help"][:rng.choice([1, 2, 2, 3, 4])]
    unsigned = rng.choice([0, 0.2, 0.4])
    sources = rng.choice([0.1, 0.4])
    quiet = rng.choice([0.1, 0.3, 0.5])  # how many of the events are pings
    events = []
    for user in users:
        # Users often act at the very same times.
        now = base + rng.choice([0, 0, 0, rng.randint(0, 3 * idle)])
        start, page = now, rng.choice(pages)
        back = False  # back at the very second of the leave
        for _ in range(rng.randint(8, 60 // len(users))):
            chance = rng.random()
            kind = "ping" if chance < quiet else "leave" if chance < quiet + 0.1 else "click"
            kind = "click" if back else kind
            if kind == "click" and rng.random() < 0.5:
                page = rng.choice(pages)
            source = rng.choice(["ad", "mail"]) if kind == "click" and rng.random() < sources else None
            events.append({"time": now, "device": rng.choice(devices),
                           "user": None if rng.random() < unsigned else user, "type": kind,
                           "page": page if kind == "click" else None, "source": source})
            gap = rng.choice([0, 0, 1, idle - 1, idle - 1, idle, idle, idle + 1, repeat, repeat, repeat + 1, repeat // 2 + 1,
                              idle // 2, idle // 2 + 1, rng.randint(0, idle), rng.randint(0, 2 * idle)])
            if rng.random() < 0.3:  # onto the longest time a session can last, or just past it
                edge = start + longest + rng.choice([0, 0, 0, 1, -1])
                gap = edge - now if now < edge <= now + 3 * idle else gap
            back = kind == "leave" and rng.random() < 0.5
            gap = 0 if back else gap
            if gap >= idle or kind == "leave" or now + gap - start > longest:
                start = now + gap  # about where the next session begins
            now += max(0, gap)
    # Listed in no order, or in order of time with those of the same time mixed.
    rng.shuffle(events)
    if rng.random() < 0.3:
        events.sort(key=lambda event: event["time"])
    return {"events": events, "idle": idle, "max_length": longest, "repeat": repeat}
