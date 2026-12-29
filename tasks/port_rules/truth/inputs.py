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


# For the gap of docs/truth-gaps.md. Nothing above uses what follows.

def _pieces(rng):
    """A range in which one rule (or the default) decides the most ports in separate pieces, and another one the longest single stretch."""
    while True:
        size, scale = rng.choice([5, 7, 9, 12, 20, 40]), rng.choice([1, 1, 1, 2, 10, 1000])
        by_default = rng.random() < 0.25  # the wide one below the others is the default, not a rule
        spans = []  # (first, last, action) of the rules on top of it, each one stronger than those before
        for _ in range(rng.randint(1, 2 + size // 4)):
            first = rng.randrange(size)
            last = min(size - 1, first + rng.randint(0, size // 2))
            spans.append((first, last, "reset" if rng.random() < 0.15 else "open"))
        final_first = not by_default and rng.random() < 0.3  # the stronger ones are read first and are final
        numbers = [len(spans) - n if final_first else n + 1 + (not by_default) for n in range(len(spans))]
        wide = 0 if by_default else len(spans) + 1 if final_first else 1
        decides = [wide] * size
        for number, (first, last, action) in zip(numbers, spans):
            decides[first : last + 1] = [number if action == "open" else 0 if by_default else None] * (last + 1 - first)
        if _most(decides) != _longest(decides):
            break
    limit = None if by_default else rng.choice([None, None, 5, 10])
    base = rng.choice([1000, 5000, LAST + 1 - size * scale]) if scale > 1 else rng.choice([80, 1000, LAST + 1 - size])
    protocol = rng.choice(["tcp", "udp", "any", "any"])
    fixed = {"protocol": protocol, "enabled": True}
    rules = []
    for first, last, action in spans:
        own = limit if final_first or limit is None else rng.choice([None, limit, limit + 1])  # the lowest is always `limit`
        rules.append(_rule(rng, base + first * scale, base + (last + 1) * scale - 1, action, own, final=final_first, **fixed))
    if by_default:
        ends = [(1, base - 1), (base + size * scale, LAST)]
        rules = [_rule(rng, *end, "close", final=False, **fixed) for end in ends if end[0] <= end[1]] + rules
    else:
        rules.insert(0, _rule(rng, base, base + size * scale - 1, "open", limit, final=False, **fixed))
    if final_first:
        rules.reverse()
    if limit is not None and not final_first:  # a reset cancels the limit of the wide rule, so a rule after it needs its own
        for rule in rules:
            if rule["action"] == "open":
                rule["limit"] = limit
    for _ in range(rng.choice([0, 0, 1, 3, 8])):  # rules for a few ports far below, or switched off
        first = rng.randint(1, 60)
        extra = _rule(rng, first, first + rng.randint(0, 4), rng.choice(["open", "open", "close"]), rng.choice([None, 5]))
        rules.insert(rng.randint(0, len(rules)), extra | {"protocol": rng.choice(["tcp", "udp", "any"])})
    for before, rule in reversed(list(zip(rules, rules[1:]))):
        if before["protocol"] == rule["protocol"] and rng.random() < 0.3:
            rule["protocol"] = None
    gap = max(map(len, "".join("x" if n is None else " " for n in decides).split()), default=0) * scale
    return {"rules": rules, "default": "open" if by_default else "close", "max_gap": min(LAST, gap + rng.choice([0, 0, 1, 3]))}


def _most(decides):
    """The number that decides the most places, the highest one of several."""
    return max((decides.count(number), number) for number in decides if number is not None)[1]


def _longest(decides):
    """The number with the longest stretch of places without another one, the highest one of several."""
    best, length = (0, 0), 0
    for n, number in enumerate(decides):
        length = length + 1 if n and decides[n - 1] == number else 1
        if number is not None:
            best = max(best, (length, number))
    return best[1]


GAPS = [("separate_pieces", 150, _pieces)]
