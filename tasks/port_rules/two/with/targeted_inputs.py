"""Allowed inputs for port_rules: a few groups of rules, each on its own small stretch of ports, listed interleaved."""

LAST = 65535
WIDTH = 60  # ports kept for one group


def generate(rng):
    large = rng.random() < 0.05
    default = "close" if rng.random() < 0.65 else "open"
    max_gap = rng.choice([0, 1, 2, 2, 3, 3, 4, 5, 7])
    groups = []
    for base in _bases(rng, rng.randint(12, 16) if large else rng.randint(3, 5)):
        make = rng.choice([_gaps, _gaps, _shares, _shares, _limits, _resets, _finals, _jumble, _between])
        protocol = rng.choice(["tcp", "udp", "any", "any"])
        rules = make(rng, base, max_gap, protocol)
        if default == "open" and make is not _resets and rng.random() < 0.6:
            rules.insert(0, _rule(protocol, max(1, base - 3), min(LAST, base + WIDTH - 4), "close"))
        groups.append(rules)
    rules = _interleave(rng, groups)
    if rng.random() < 0.12:
        rules.insert(0, _rule("any", 1, LAST, rng.choice(["open", "close"])))
    for _ in range(rng.randint(1, 3)):
        near = rng.choice(rules)
        off = _rule(rng.choice(["tcp", "udp", "any"]), near["from"], near["to"], rng.choice(["open", "close", "reset"]),
                    final=rng.random() < 0.5)
        off["enabled"] = False
        if off["action"] == "open":
            off["limit"] = rng.choice([None, 1])
        at = rng.randint(0, len(rules))
        if at < len(rules) and rng.random() < 0.6:
            off["protocol"] = rules[at]["protocol"]
        rules.insert(at, off)
    if rng.random() < 0.04:
        max_gap = rng.choice([0, 1000, 20000, LAST])
    rules = rules[:92]
    return {"rules": _written(rng, rules), "default": default, "max_gap": max_gap}


def _rule(protocol, first, last, action="open", limit=None, final=False):
    return {"enabled": True, "protocol": protocol, "from": first, "to": last, "action": action, "limit": limit,
            "final": final}


def _bases(rng, n):
    """First ports of n stretches that don't touch, sometimes at the very ends."""
    start = rng.choice([1, 4, 50, 1000, 30000, LAST - n * WIDTH - 20])
    bases = [start + i * WIDTH + rng.randint(0, 4) for i in range(n)]
    if start == 1:
        bases[0] = 1
    if rng.random() < 0.25:
        bases[-1] = LAST - rng.randint(3, 25)
    return bases


def _interleave(rng, groups):
    groups = [list(group) for group in groups if group]
    result = []
    while groups:
        group = rng.choice(groups)
        result.append(group.pop(0))
        groups = [g for g in groups if g]
    return result


def _written(rng, rules):
    """Cuts off what lies beyond the last port, and uses null for `to` and `protocol` where that means the same."""
    result, before = [], "any"
    for rule in rules:
        rule = dict(rule)
        rule["from"] = min(max(rule["from"], 1), LAST)
        rule["to"] = min(max(rule["to"], rule["from"]), LAST)
        if rule["to"] == rule["from"] and rng.random() < 0.7:
            rule["to"] = None
        protocol = rule["protocol"]
        if protocol == before and rng.random() < 0.7:
            rule["protocol"] = None
        before = protocol
        result.append(rule)
    return result


def _limit(rng):
    return rng.choice([None, None, 5, 10, 200])


def _other(rng, protocol):
    return {"tcp": "udp", "udp": "tcp"}.get(protocol) or rng.choice(["tcp", "udp"])


def _gaps(rng, base, max_gap, protocol):
    """Open pieces with one limit and gaps of about max_gap between them; something may happen in a gap."""
    limit, rules, port = _limit(rng), [], base
    for i in range(rng.randint(2, 4)):
        if i:
            gap = max(1, max_gap + rng.choice([0, 0, 0, 1, 1, -1]))
            inside = port + rng.randrange(gap)
            event = rng.randrange(8)
            if event < 2:
                rules.append(_rule(protocol, inside, inside, "close"))
            elif event == 2:
                rules.append(_rule(protocol, port, port + gap - 1, "close"))
                rules.append(_rule(protocol, port, port + gap - 1, "reset"))
            elif event == 3:
                rules.append(_rule(_other(rng, protocol), inside, inside, "close"))
            port += gap
        size = rng.randint(1, 4)
        rules.append(_rule(protocol, port, port + size - 1, "open", limit))
        port += size
    if rng.random() < 0.5:
        rng.shuffle(rules)
    return rules


def _shares(rng, base, max_gap, protocol):
    """Several rules with one limit share a range, often equally."""
    limit = _limit(rng)
    size = rng.randint(1, 5)
    kind = rng.randrange(3)
    if kind == 0:  # side by side
        rules, port = [], base
        for _ in range(rng.randint(2, 4)):
            width = max(1, size + rng.choice([0, 0, 0, 1, -1]))
            rules.append(_rule(protocol, port, port + width - 1, "open", limit))
            port += width
        rng.shuffle(rules)
        return rules
    if kind == 1:  # one rule on both sides of another
        left, right = rng.randint(1, 4), rng.randint(1, 4)
        middle = max(1, left + right + rng.choice([0, -1, -1, 1]))
        return [_rule(protocol, base, base + left + middle + right - 1, "open", limit),
                _rule(protocol, base + left, base + left + middle - 1, "open", limit)]
    # a small stretch closed at both ends, where a rule opens about half and the rest is left alone
    end = base + 2 * size + rng.choice([0, 0, 1, -1]) + 1
    opened = _rule(protocol, base + 1, base + size, "open", rng.choice([None, None, limit]))
    return [_rule(protocol, base, base, "close"), opened, _rule(protocol, end, end, "close")]


def _limits(rng, base, max_gap, protocol):
    """Opens on top of each other with different limits, some closed again in between."""
    end = base + rng.randint(2, 9)
    limits = rng.choice([[5, 10], [10, 5], [5, None], [None, 5], [5, 10, None], [10, 5, 200], [200, 5, 10]])
    rules = []
    for limit in limits:
        rules.append(_rule(protocol, base + rng.randint(0, 2), end + rng.randint(0, 3), "open", limit))
        if rng.random() < 0.4:
            rules.append(_rule(protocol, base, end + rng.randint(-1, 3), "close"))
    if rules[-1]["action"] == "close":
        rules.append(_rule(protocol, base, end, "open", rng.choice([None, 10])))
    if rng.random() < 0.5:
        rules.append(_rule(protocol, end + 1, end + 6, "open", rng.choice([5, 10])))
    return rules


def _resets(rng, base, max_gap, protocol):
    """Opened or closed, reset in part, and perhaps opened again."""
    end = base + rng.randint(4, 10)
    middle = rng.randint(base + 1, end - 1)
    rules = [_rule(protocol, base, end, "open", rng.choice([None, 5, 5]))]
    if rng.random() < 0.5:
        rules.append(_rule(protocol, base, end, "close"))
    rules.append(_rule(protocol, middle, end + rng.randint(-1, 2), "reset", final=rng.random() < 0.3))
    if rng.random() < 0.65:
        rules.append(_rule(protocol, base + rng.randint(0, 1), end + 1, "open", rng.choice([None, None, 10])))
    return rules


def _finals(rng, base, max_gap, protocol):
    """A final rule on a few ports, then rules on more ports."""
    end = base + rng.randint(4, 10)
    rules = []
    if rng.random() < 0.5:
        rules.append(_rule(protocol, base, end, "open", rng.choice([None, 10])))
    first = rng.randint(base, end - 1)
    action = rng.choice(["open", "open", "close", "reset"])
    limit = rng.choice([None, 10, 200]) if action == "open" else None
    rules.append(_rule(protocol, first, rng.randint(first, end), action, limit, True))
    for _ in range(rng.randint(1, 2)):
        action = rng.choice(["open", "open", "close", "reset"])
        rules.append(_rule(protocol, base + rng.randint(0, 1), end + 2, action,
                           rng.choice([None, 5]) if action == "open" else None))
    return rules


def _between(rng, base, max_gap, protocol):
    """Two pieces with one limit and a piece with another limit between them."""
    a, b = rng.sample([None, 5, 10], 2)
    one, two = rng.randint(0, 1), rng.randint(0, 1)
    size = rng.randint(1, 2)
    second = base + 3 + one
    third = second + size + two
    rules = [_rule(protocol, base, base + 2, "open", a), _rule(protocol, second, second + size - 1, "open", b),
             _rule(protocol, third, third + 2, "open", a)]
    rng.shuffle(rules)
    return rules


def _jumble(rng, base, max_gap, protocol):
    """Any rules at all within a few ports."""
    rules = []
    for _ in range(rng.randint(3, 6)):
        first = base + rng.randint(0, 12)
        action = rng.choice(["open", "open", "open", "close", "reset"])
        rules.append(_rule(rng.choice([protocol, protocol, "any", "tcp", "udp"]), first, first + rng.randint(0, 6), action,
                           rng.choice([None, None, 5, 10]) if action == "open" else None, rng.random() < 0.15))
    return rules
