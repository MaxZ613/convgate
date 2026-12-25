"""Truth inputs: mostly few ports and close to the boundaries. No grader sees them."""

LAST = 65535


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _gaps, _gaps, _limits, _limits, _shares, _inherited, _extreme])(rng)


def _rule(rng, first, last, action, limit=None, **fields):
    if first == last and rng.random() < 0.6:
        last = None
    rule = {"enabled": rng.random() < 0.9, "protocol": rng.choice(["tcp", "tcp", "udp", "any", "any", None, None]),
            "from": first, "to": last, "action": action, "limit": limit if action == "open" else None,
            "final": rng.random() < 0.12}
    return rule | fields


def _base(rng):
    """The lowest port of a small area, sometimes at one end of all ports."""
    return rng.choice([1, 80, 1000, LAST - 14])


def _mixed(rng):
    """A bit of everything on fifteen ports."""
    base = _base(rng)
    rules = []
    for _ in range(rng.randint(0, 9)):
        first = rng.randint(0, 14)
        last = first if rng.random() < 0.3 else rng.randint(first, min(14, first + 7))
        action = rng.choice(["open", "open", "open", "close", "reset"])
        rules.append(_rule(rng, base + first, base + last, action, rng.choice([None, None, 5, 10, 20])))
    return {"rules": rules, "default": rng.choice(["close", "close", "open"]), "max_gap": rng.randint(0, 4)}


def _gaps(rng):
    """Open ranges with gaps of about the largest size that is left out, some of them closed by a rule."""
    port, max_gap = _base(rng) % 60_000, rng.randint(0, 3)
    limit = rng.choice([None, 10])
    rules, extra = [], []
    for _ in range(rng.randint(2, 5)):
        size = rng.randint(1, 4)
        own = limit if rng.random() < 0.85 else 7
        rules.append(_rule(rng, port, port + size - 1, "open", own, protocol="tcp", enabled=True, final=False))
        gap = max(0, max_gap + rng.choice([-1, 0, 0, 1]))
        if gap and rng.random() < 0.35:
            closed = port + size + rng.randint(0, gap - 1)
            extra.append(_rule(rng, closed, closed, rng.choice(["close", "close", "reset"]), protocol="any"))
        port += size + gap
    rng.shuffle(rules)
    rules += extra
    return {"rules": rules, "default": "close", "max_gap": max_gap}


def _limits(rng):
    """Rules on top of each other with different limits, and close, reset and final ones between them."""
    base = _base(rng) % 60_000
    rules = []
    for _ in range(rng.randint(2, 7)):
        first = rng.randint(0, 3)
        action = rng.choice(["open", "open", "open", "close", "reset"])
        rules.append(_rule(rng, base + first, base + first + rng.randint(1, 6), action,
                           rng.choice([None, 1, 2, 3, 100]), protocol=rng.choice(["any", "any", None, "udp"])))
    return {"rules": rules, "default": rng.choice(["open", "close"]), "max_gap": rng.randint(0, 3)}


def _shares(rng):
    """Ranges decided by several rules with nearly the same number of ports each."""
    port, size = _base(rng) % 60_000, rng.randint(1, 4)
    rules = []
    for _ in range(rng.randint(2, 5)):
        length = max(1, size + rng.choice([0, 0, 0, 1, -1]))
        rules.append(_rule(rng, port, port + length - 1, "open", None, protocol="any", final=False))
        port += length + rng.choice([0, 0, 0, 1])
    rng.shuffle(rules)
    return {"rules": rules, "default": "close", "max_gap": rng.randint(0, 2)}


def _inherited(rng):
    """Rules without a protocol after ones that are switched off, or without a protocol themselves."""
    base = _base(rng) % 60_000
    rules = []
    for n in range(rng.randint(1, 7)):
        rules.append(_rule(rng, base + 2 * n, base + 2 * n + rng.randint(0, 3), rng.choice(["open", "open", "close"]),
                           rng.choice([None, 5]), protocol=rng.choice(["tcp", "udp", "any", None, None, None]),
                           enabled=rng.random() < 0.6))
    return {"rules": rules, "default": "close", "max_gap": rng.randint(0, 2)}


def _extreme(rng):
    """Up to 100 rules on all ports, the largest limits and gaps, and sometimes no rules."""
    rules = []
    for _ in range(rng.choice([0, 1, 5, 30, 100])):
        first = rng.choice([1, LAST, rng.randint(1, LAST)])
        last = rng.choice([first, LAST, rng.randint(first, min(LAST, first + 3000))])
        rules.append(_rule(rng, first, last, rng.choice(["open", "open", "close", "reset"]),
                           rng.choice([None, 1, 1_000_000]), final=rng.random() < 0.03))
    return {"rules": rules, "default": rng.choice(["open", "close"]), "max_gap": rng.choice([0, 100, 5000, LAST])}
