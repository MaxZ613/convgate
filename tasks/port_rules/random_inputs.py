"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at touching ranges, small gaps or equal counts, on purpose. Don't tune it to catch more.
"""


def generate(rng):
    """One input. `rng` is a random.Random."""
    return {
        "rules": [_rule(rng) for _ in range(rng.randint(0, 15))],
        "default": rng.choice(["open", "close"]),
        "max_gap": rng.randint(0, 1000),
    }


def _rule(rng):
    first = rng.randint(1, 65535)
    action = rng.choice(["open", "open", "close", "reset"])
    return {
        "enabled": rng.random() < 0.85,
        "protocol": rng.choice(["tcp", "udp", "any", None]),
        "from": first,
        "to": None if rng.random() < 0.25 else rng.randint(first, 65535),
        "action": action,
        "limit": rng.randint(1, 500) if action == "open" and rng.random() < 0.5 else None,
        "final": rng.random() < 0.15,
    }
