"""Inputs with several small groups of rules, each group on its own ports, their rules mixed in the list."""

LAST = 65535


def generate(rng):
    default = "close" if rng.random() < 0.65 else "open"
    max_gap = rng.choice([0, 1, 1, 2, 2, 3, 3, 4, 5, 7, 12]) if rng.random() < 0.95 else rng.choice([300, 5000, LAST])
    gap = min(max_gap, 12)
    makers = [_gaps, _gaps, _shares, _soup, _soup, _limits] if default == "close" else \
        [_walls, _walls, _shares, _soup, _soup, _limits]
    large = rng.random() < 0.06
    count = rng.randint(14, 18) if large else rng.randint(3, 5)
    groups = []
    port = 1 if rng.random() < 0.3 else rng.randint(2, 3000)
    for i in range(count):
        rules = rng.choice(makers)(rng, gap)
        width = max(rule["to"] for rule in rules) + 1
        if i == count - 1 and rng.random() < 0.25:
            port = LAST + 1 - width
        protocol = rng.choice(["tcp", "udp", "any", "any"])
        for rule in rules:
            rule["from"] += port
            rule["to"] += port
            rule["protocol"] = protocol if rng.random() < 0.9 else rng.choice(["tcp", "udp", "any"])
        groups.append(rules)
        port += width + (rng.randint(0, gap + 2) if rng.random() < 0.3 else rng.randint(gap + 2, 60 if large else 3000))
    rules = _mix(rng, groups)
    if rng.random() < 0.08:
        action = rng.choice(["open", "close"])
        rules.insert(0, dict(_rule(action, 0, 0, _limit(rng) if action == "open" else None),
                             **{"from": 1, "to": LAST, "protocol": "any"}))
    return {"rules": _write(rng, rules[:96]), "default": default, "max_gap": max_gap}


def _rule(action, first, last, limit=None, final=False):
    return {"enabled": True, "protocol": "any", "from": first, "to": last, "action": action, "limit": limit,
            "final": final}


def _limit(rng):
    return rng.choice([None, None, 5, 10, 20]) if rng.random() < 0.94 else rng.choice([1, 1_000_000])


def _mix(rng, groups):
    """All rules in one list. The order inside each group stays."""
    order = [i for i, group in enumerate(groups) for _ in group]
    rng.shuffle(order)
    left = [iter(group) for group in groups]
    return [next(left[i]) for i in order]


def _write(rng, rules):
    """Adds rules that are switched off, and writes some protocols and ends as null."""
    result, before = [], "any"
    room = 100 - len(rules)
    for rule in rules:
        if room > 0 and rng.random() < 0.15:
            room -= 1
            action = rng.choice(["open", "close", "reset"])
            off = dict(_rule(action, rule["from"], rule["to"], _limit(rng) if action == "open" else None,
                             rng.random() < 0.3), enabled=False)
            off["protocol"] = rule["protocol"] if rng.random() < 0.7 else rng.choice(["tcp", "udp", "any"])
            result.append(off)
        result.append(rule)
    for rule in result:
        same, before = rule["protocol"] == before, rule["protocol"]
        if same and rng.random() < 0.6:
            rule["protocol"] = None
        if rule["to"] == rule["from"] and rng.random() < 0.7:
            rule["to"] = None
    return result


def _gaps(rng, gap):
    """Open blocks with gaps around max_gap between them, some with a port that a rule closes or resets."""
    limit, rules, extra, port = _limit(rng), [], [], 0
    for i in range(rng.randint(2, 4)):
        if i:
            size = max(0, gap + rng.choice([-1, 0, 0, 0, 1]))
            kind = rng.random()
            if size and kind < 0.4:
                first = port + rng.choice([0, size - 1, rng.randrange(size)])
                if kind < 0.2:
                    extra.append(_rule("close", first, first))
                else:
                    extra.append(_rule(rng.choice(["open", "close"]), port, port + size - 1))
                    extra.append(_rule("reset", port, port + size - 1))
            port += size
        size = rng.choice([1, 1, 2, 3])
        rules.append(_rule("open", port, port + size - 1, limit if rng.random() < 0.8 else _limit(rng)))
        port += size
    rng.shuffle(rules)
    return rules + extra if rng.random() < 0.5 else extra + rules


def _shares(rng, gap):
    """Neighbouring blocks of different rules with the same limit, of equal or nearly equal size."""
    limit, size = _limit(rng), rng.randint(1, 3)
    if rng.random() < 0.5:
        a, b, c = rng.randint(1, 3), rng.randint(1, 4), rng.randint(1, 3)
        rules = [_rule("open", 0, a + b + c - 1, limit), _rule("open", a, a + b - 1, limit),
                 _rule("open", a + b + c, a + b + c + rng.randint(0, 2), limit)]
    else:
        rules, port = [], 0
        for _ in range(rng.randint(2, 4)):
            width = size + rng.choice([0, 0, 0, 1])
            rules.append(_rule("open", port, port + width - 1, limit))
            port += width
        rng.shuffle(rules)
    return rules


def _walls(rng, gap):
    """Ports left to the default between two closed ones, and rules that decide about half of them."""
    width = rng.randint(2, 6)
    rules = [_rule("close", 0, 0), _rule("close", width + 1, width + 1)]
    for _ in range(rng.randint(1, 2)):
        size = min(width, rng.choice([1, width // 2, (width + 1) // 2]))
        first = rng.randint(1, width + 1 - size)
        rules.append(_rule("open", first, first + size - 1, rng.choice([None, None, None, 5])))
    if rng.random() < 0.4:
        first = rng.randint(1, width)
        rules.append(_rule("reset", first, rng.randint(first, width)))
    return rules


def _limits(rng, gap):
    """Several rules on the same few ports, most of them open with a limit."""
    width = rng.randint(2, 5)
    rules = [_rule("open", 0, width, rng.choice([5, 10, 20]))]
    for _ in range(rng.randint(1, 3)):
        action = rng.choice(["open", "open", "close", "reset"])
        first = rng.choice([0, 0, rng.randint(0, width)])
        rules.append(_rule(action, first, rng.choice([width, rng.randint(first, width)]),
                           _limit(rng) if action == "open" else None, rng.random() < 0.2))
    first = rng.randint(0, width)
    rules.append(_rule("open", first, width, _limit(rng)))
    return rules


def _soup(rng, gap):
    """Rules of all kinds on a few ports."""
    width = rng.randint(4, 14)
    rules = []
    for _ in range(rng.randint(3, 6)):
        action = rng.choice(["open", "open", "open", "close", "reset"])
        first = rng.randrange(width)
        last = min(width, first + rng.choice([0, 1, 2, 4, 8]))
        rules.append(_rule(action, first, last, _limit(rng) if action == "open" else None, rng.random() < 0.2))
    return rules
