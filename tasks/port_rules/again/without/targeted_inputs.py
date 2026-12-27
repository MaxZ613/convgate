"""Inputs aimed at the rules of spec.md: a handful of small port areas, each about one or two of the rules."""

LAST_PORT = 65535
TOP_LIMIT = 1_000_000


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    max_gap = rng.choice([0, 1, 2, 2, 3, 3, 4, 5, 7, 10])
    default = rng.choice(["close", "close", "close", "open"])
    areas = [area for area in (_chain, _chain, _closed_gap, _limits, _reset, _final, _shares, _default_share)
             if rng.random() < 0.9]
    if rng.random() < 0.1:
        areas += rng.choices([_chain, _closed_gap, _limits, _reset, _final, _shares], k=5)
    rng.shuffle(areas)
    blocks, port = [], rng.choice([1, 1, 2, rng.randint(1, 60000)])
    for area in areas:
        rules, end = area(rng, port, max_gap)
        protocol = rng.choice(["tcp", "udp", "any"])
        for rule in rules:
            rule["protocol"] = protocol
        if default == "open" and rng.random() < 0.7:
            rules.insert(0, _rule(port, end + rng.randint(0, 2), "close", protocol="any"))
        blocks.append(rules)
        port = end + rng.choice([1, max_gap + 1, max_gap + 2, max_gap + 5])
    if rng.random() < 0.3:  # the areas end at the last port
        shift = LAST_PORT - max((_last(rule) for rules in blocks for rule in rules), default=LAST_PORT)
        for rule in (rule for rules in blocks for rule in rules):
            rule["from"] += shift
            rule["to"] += shift
    rules = _mixed(rng, blocks) if rng.random() < 0.35 else [rule for rules in blocks for rule in rules]
    if rng.random() < 0.15:
        first = rng.randint(1, LAST_PORT)
        rules.insert(rng.randint(0, len(rules)), _rule(first, rng.randint(first, LAST_PORT), rng.choice(["open", "close"])))
    rules = _with_disabled(rng, rules)
    _shorten(rng, rules)
    return {"rules": rules, "default": default, "max_gap": max_gap}


def _rule(first, last, action="open", limit=None, final=False, protocol="any", enabled=True):
    return {"enabled": enabled, "protocol": protocol, "from": first, "to": last, "action": action, "limit": limit,
            "final": final}


def _last(rule):
    return rule["from"] if rule["to"] is None else rule["to"]


def _limit(rng):
    return rng.choice([None, None, 1, TOP_LIMIT, rng.randint(2, 9), rng.randint(10, 500)])


def _chain(rng, port, max_gap):
    """Open pieces with gaps around max_gap, often of equal width, now and then one with another limit."""
    limit, width, rules = _limit(rng), rng.randint(1, 4), []
    for _ in range(rng.randint(3, 5)):
        size = width if rng.random() < 0.7 else rng.randint(1, 7)
        rules.append(_rule(port, port + size - 1, limit=limit if rng.random() < 0.85 else _limit(rng)))
        end = port + size - 1
        port = end + 1 + rng.choice([0, max_gap, max_gap, max_gap, max(0, max_gap - 1), max_gap + 1])
    if rng.random() < 0.6:
        rng.shuffle(rules)
    return rules, end


def _closed_gap(rng, port, max_gap):
    """Two pieces with a short gap, part of which a rule closes, sometimes only until a reset."""
    limit, size, gap = _limit(rng), rng.randint(1, 5), max(1, max_gap - rng.choice([0, 0, 1]))
    second = port + size + gap
    end = second + rng.randint(1, 5) - 1
    first = rng.randint(port + size, second - 1)
    last = rng.choice([first, second - 1])
    rules = [_rule(port, port + size - 1, limit=limit), _rule(second, end, limit=limit), _rule(first, last, "close")]
    if rng.random() < 0.5:
        rng.shuffle(rules)
    if rng.random() < 0.4:
        rules.append(_rule(first, last, "reset"))
    return rules, end


def _limits(rng, port, max_gap):
    """Several open rules with limits over each other, with a close rule in between."""
    end = port + rng.randint(5, 14)
    low = rng.randint(1, 50)
    limits = [low, rng.choice([None, low + rng.randint(1, 50)])]
    if rng.random() < 0.3:
        limits.reverse()
    middle = rng.randint(port + 1, end - 1)
    rules = [_rule(port, end, limit=limits[0]), _rule(middle, end, "close"),
             _rule(rng.randint(port, middle), rng.randint(middle, end), limit=limits[1])]
    if rng.random() < 0.3:
        rules.append(_rule(rng.randint(port, end), end, limit=_limit(rng)))
    return rules, end


def _reset(rng, port, max_gap):
    """A reset of part of an open or closed piece, then often another open rule."""
    end = port + rng.randint(6, 14)
    first = rng.randint(port + 1, end - 2)
    last = min(end - 1, first + rng.choice([0, max(0, max_gap - 1), max_gap]))
    rules = [_rule(port, end, limit=rng.choice([None, rng.randint(1, 20)])),
             _rule(first, last, "reset", final=rng.random() < 0.25)]
    if rng.random() < 0.3:
        rules.insert(1, _rule(first, last, "close"))
    if rng.random() < 0.6:
        rules.append(_rule(rng.randint(first, last), end, limit=rng.choice([None, rng.randint(21, 60)])))
    return rules, end


def _final(rng, port, max_gap):
    """A final rule, then rules that reach beyond its ports."""
    end = port + rng.randint(6, 14)
    first = rng.randint(port, end - 2)
    last = rng.randint(first, end - 1)
    action = rng.choice(["open", "open", "close"])
    rules = [_rule(first, last, action, limit=_limit(rng) if action == "open" else None, final=True)]
    if rng.random() < 0.5:
        rules.insert(0, _rule(port, end, limit=_limit(rng)))
    for _ in range(rng.randint(1, 2)):
        action = rng.choice(["open", "open", "close", "reset"])
        rules.append(_rule(rng.randint(port, first), rng.randint(last, end), action,
                           limit=rng.randint(1, 5) if action == "open" and rng.random() < 0.6 else None))
    return rules, end


def _shares(rng, port, max_gap):
    """One range that several rules decide: a wide rule, partly taken over by later ones, often with equal shares."""
    share, parts = rng.randint(1, 4), rng.randint(2, 4)
    end = port + share * parts - 1
    end += rng.choice([0, 0, 1])
    limit = _limit(rng)
    rules = [_rule(port + share * i, port + share * (i + 1) - 1, limit=limit) for i in range(parts)]
    rng.shuffle(rules)
    rules = [_rule(port, end, limit=limit), *rules[:rng.randint(1, parts)]]
    return rules, end


def _default_share(rng, port, max_gap):
    """In a closed area, ports that go back to the default next to ports that a rule opens, often equally many."""
    first, share = port + rng.randint(0, 2), rng.randint(1, 3)
    second = first + share
    last = second + share - 1 + rng.choice([0, 0, 1])
    end = last + rng.randint(1, 2)
    parts = [_rule(first, second - 1), _rule(second, last, "reset")]
    if rng.random() < 0.5:
        parts.reverse()
    return [_rule(port, end, "close"), *parts], end


def _mixed(rng, blocks):
    """All rules in one list; those of one area keep their order."""
    order = [i for i, rules in enumerate(blocks) for _ in rules]
    rng.shuffle(order)
    left = [iter(rules) for rules in blocks]
    return [next(left[i]) for i in order]


def _with_disabled(rng, rules):
    """Adds switched-off rules, some of them with the protocol that the next rule takes over."""
    result = []
    for rule in rules:
        if rng.random() < 0.13:
            action = rng.choice(["open", "close", "reset"])
            first = max(1, rule["from"] - rng.randint(0, 3))
            result.append(_rule(first, min(LAST_PORT, rule["to"] + rng.randint(0, 3)), action,
                                limit=1 if action == "open" else None, final=rng.random() < 0.5,
                                protocol=rule["protocol"], enabled=False))
        result.append(rule)
    return result


def _shorten(rng, rules):
    """Writes null for a protocol that the rule before has, and for a last port that is the first one."""
    before = "any"
    for rule in rules:
        protocol = rule["protocol"]
        if protocol == before and rng.random() < 0.6:
            rule["protocol"] = None
        before = protocol
        if rule["to"] == rule["from"] and rng.random() < 0.6:
            rule["to"] = None
