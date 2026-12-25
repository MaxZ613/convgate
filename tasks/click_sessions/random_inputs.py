"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at exact limits or equal times, on purpose. Don't tune it to catch more.
"""
USERS = ["ana", "ben", "cleo", "dev"]
DEVICES = ["phone-1", "phone-2", "laptop-1", "tablet-1"]
PAGES = ["home", "search", "cart", "help", "news"]
SOURCES = ["mail", "ad", "social"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    start = rng.randint(0, 1_000_000)
    span = rng.randint(600, 20_000)
    return {
        "events": [_event(rng, start, span) for _ in range(rng.randint(0, 60))],
        "idle": rng.randint(60, 3600),
        "max_length": rng.randint(600, 14_400),
        "repeat": rng.randint(0, 60),
    }


def _event(rng, start, span):
    kind = rng.choices(["click", "ping", "leave"], [70, 22, 8])[0]
    click = kind == "click"
    return {
        "time": start + rng.randint(0, span),
        "device": rng.choice(DEVICES),
        "user": rng.choice(USERS) if rng.random() < 0.75 else None,
        "type": kind,
        "page": rng.choice(PAGES) if click else None,
        "source": rng.choice(SOURCES) if click and rng.random() < 0.3 else None,
    }
