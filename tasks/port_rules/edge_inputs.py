"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- no rules at all
- a rule for one port, written with `to` null and with `to` equal to `from`
- the lowest port 1 and the highest port 65535
- a rule without protocol: as the first rule, after another one without, after a rule that is switched off
- a rule that is switched off but would change the result, also one with `final`
- a rule after a `final` one for the same port
- a reset after an open rule with a limit, and another open rule after the reset
- a lower, a higher and no limit after an open rule with a limit; a close rule between two open rules
- touching ranges with the same limit from different rules, and touching ranges with different limits
- a gap closed by default of `max_gap` ports, one fewer and one more
- a short gap closed by a rule, wholly or in one port
- a short gap that a rule closed and a reset gave back to the default
- a short gap between ranges with different limits
- two rules that decide equally many ports of a range, and a rule as many as the default
- default open and default close; `max_gap` 0 and 65535
"""
TOP = 65535


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    gap = rng.choice([0, 0, 1, 1, 2, 2, 3, 3, 5, 8, TOP, TOP])
    default = "close" if rng.random() < 0.7 else "open"
    if rng.random() < 0.05:
        return {"rules": [], "default": default, "max_gap": gap}
    if rng.random() < 0.05:
        blocks = [_place(rng, _chain(rng, gap, default, rng.randint(15, 30)), "middle")]
    else:
        makers = rng.sample([_chain, _chain, _stack, _stack, _tie], rng.randint(1, 3))
        places = rng.sample(["low", "middle", "high"], len(makers))
        blocks = [_place(rng, make(rng, gap, default), place) for make, place in zip(makers, places)]
    rules = []
    while any(blocks):  # mix the blocks, keeping the order inside each
        rules.append(rng.choice([block for block in blocks if block]).pop(0))
    return {"rules": _leave_out_protocols(rng, rules)[:100], "default": default, "max_gap": gap}


def _rule(first, last, action="open", limit=None, final=False, enabled=True):
    return {"enabled": enabled, "protocol": "any", "from": first, "to": last, "action": action, "limit": limit,
            "final": final}


def _chain(rng, gap, default, count=None):
    """Open ranges in a row, with gaps around the largest one that is left out."""
    limit, other = rng.choice([None, 10]), rng.choice([20, 30])
    ranges, extra, at = [], [], 0
    for _ in range(count or rng.randint(2, 5)):
        length = rng.randint(1, 4)
        ranges.append(_rule(at, at + length - 1, limit=limit if rng.random() < 0.75 else other))
        at += length
        width = min(rng.choice([0, gap - 1, gap, gap, gap + 1, gap + 1]), rng.randint(15, 25))
        width = max(width, 0)
        if width:
            first, last = at, at + width - 1
            one = rng.randint(first, last)
            kind = rng.random()
            if default == "open" or kind < 0.1:
                extra.append(_rule(first, last, "close"))
            elif kind < 0.35:
                extra.append(_rule(one, one, "close"))
            elif kind < 0.47:
                extra += [_rule(first, last, "close"), _rule(first, last, "reset")]
            elif kind < 0.55:
                extra.append(_rule(one, one, "close", enabled=False))
        at += width
    rng.shuffle(ranges)
    return ranges + extra


def _stack(rng, gap, default):
    """Rules on top of each other, with shared first and last ports."""
    cuts = sorted(rng.sample(range(13), 5))
    rules = []
    for _ in range(rng.randint(3, 7)):
        first, last = sorted(rng.choices(cuts, k=2))
        if rules and rng.random() < 0.4:
            first, last = rules[-1]["from"], rules[-1]["to"]
        action = rng.choices(["open", "close", "reset"], [6, 2, 2])[0]
        limit = rng.choice([None, 10, 20, 20, 30]) if action == "open" else None
        rules.append(_rule(first, last, action, limit, final=rng.random() < 0.2, enabled=rng.random() < 0.85))
    return rules


def _tie(rng, gap, default):
    """A range in which rules, or a rule and the default, decide equally many ports or nearly so."""
    half, limit = rng.randint(1, 4), rng.choice([None, 10])
    if default == "open":  # ports 1 to 2 * half stay open between two closed ones
        first = rng.randint(1, half + 1)
        last = first + half - 1 + rng.choice([0, 0, -1, 1])
        return [_rule(0, 0, "close"), _rule(2 * half + 1, 2 * half + 1, "close"), _rule(first, max(first, last))]
    if rng.random() < 0.5:  # side by side, or with a gap that is left out
        shift = min(gap, 5)
        rules = [_rule(0, half - 1, limit=limit), _rule(half + shift, 2 * half + shift - 1, limit=limit)]
        rng.shuffle(rules)
        return rules
    wide = 2 * half + rng.choice([0, 0, 1])  # one rule on top of another, which keeps a piece on either side
    return [_rule(0, wide - 1, limit=limit), _rule(wide - half - half // 2, wide - half // 2 - 1, limit=limit)]


def _place(rng, rules, place):
    last = max(rule["to"] for rule in rules)
    shift = {"low": 1, "middle": rng.randint(2000, 50000), "high": TOP - last}[place]
    protocol = rng.choice(["tcp", "udp", "any"])
    for rule in rules:
        rule["protocol"] = protocol
        rule["from"] += shift
        rule["to"] += shift
        if rule["from"] == rule["to"] and rng.random() < 0.6:
            rule["to"] = None
    return rules


def _leave_out_protocols(rng, rules):
    """Write null where it means the same, sometimes after a rule put in for it that is switched off."""
    result, before = [], "any"
    for rule in rules:
        protocol = rule["protocol"]
        if protocol != before and rng.random() < 0.3:
            switched_off = _rule(rule["from"], rule["to"], "close", final=rng.random() < 0.5, enabled=False)
            result.append(switched_off | {"protocol": protocol})
            before = protocol
        if protocol == before and rng.random() < 0.6:
            rule["protocol"] = None
        result.append(rule)
        before = protocol
    return result
