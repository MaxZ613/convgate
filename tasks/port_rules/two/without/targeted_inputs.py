"""Small inputs on a few neighbouring blocks of ports, so that the rules touch, overlap and leave short gaps."""

LAST = 65535


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    max_gap = rng.choice([0, 1, 1, 2, 2, 3, 3, 4, 6, 10, 40])
    default = rng.choice(["open", "close", "close"])
    blocks, gaps = _blocks(rng, max_gap, rng.choice([5, 7, 9, 9, 12, 12, 25]))
    pool = rng.sample(range(1, 300), 2) + [rng.choice([1, 1000, 1_000_000])]
    usual = rng.choice([None, None, pool[0]])
    finals = rng.choice([0, 0.1, 0.25])

    # First a run of rules on single blocks, most of them open with the same limit. The gaps are left out.
    protocol = rng.choice(["tcp", "udp", "any", "any"])
    rules = []
    for (first, last), gap in zip(blocks, gaps):
        if not gap:
            action = "open" if rng.random() < 0.9 else rng.choice(["close", "reset"])
            limit = usual if rng.random() < 0.85 else rng.choice(pool + [None])
            rules.append(_rule(rng, protocol, first, last, action, limit, finals / 2))
    if rng.random() < 0.4:
        rng.shuffle(rules)
    # Then rules over one or more blocks, mostly read after the run.
    for _ in range(rng.choice([0, 1, 2, 3, 4, 5, 6]) if len(blocks) < 25 else 10):
        a = rng.randrange(len(blocks))
        b = min(len(blocks) - 1, a + rng.choice([0, 0, 0, 1, 1, 2, 3]))
        first, last = blocks[a][0], blocks[b][1]
        if rng.random() < 0.25:
            first, last = sorted((rng.randint(first, last), rng.randint(first, last)))
        if rng.random() < 0.05:
            first, last = 1, LAST
        action = rng.choice(["open", "open", "open", "close", "close", "reset", "reset"])
        limit = rng.choice(pool + [usual, usual, None])
        rule = _rule(rng, rng.choice(["tcp", "udp", "any", "any"]), first, last, action, limit, finals)
        rules.insert(len(rules) if rng.random() < 0.6 else rng.randint(0, len(rules)), rule)
    before = "any"
    for rule in rules:
        # Null where it keeps the protocol, and now and then where it changes it.
        now = rule["protocol"]
        if rng.random() < (0.5 if now == before else 0.12):
            rule["protocol"] = None
        else:
            before = now
        if rng.random() < 0.12:
            rule["enabled"] = False
    return {"rules": rules, "default": default, "max_gap": max_gap}


def _blocks(rng, max_gap, count):
    """Blocks of ports that touch each other, as (first, last), and whether each is a gap about as long as max_gap."""
    usual = rng.choice([1, 2, 3, 5, 10])
    gaps, widths = [], []
    for _ in range(count):
        gap = bool(gaps) and not gaps[-1] and rng.random() < 0.55
        width = rng.choice([max_gap, max_gap, max_gap + 1, max_gap - 1, 1]) if gap else rng.choice([1, 2, usual, usual, usual, 20])
        gaps.append(gap)
        widths.append(max(1, width))
    total = sum(widths)
    start = rng.choice([1, 2, LAST + 1 - total, rng.randint(1, LAST + 1 - total), rng.randint(1, LAST + 1 - total)])
    blocks = []
    for width in widths:
        blocks.append((start, start + width - 1))
        start += width
    return blocks, gaps


def _rule(rng, protocol, first, last, action, limit, finals):
    return {
        "enabled": True,
        "protocol": protocol,
        "from": first,
        "to": None if first == last and rng.random() < 0.6 else last,
        "action": action,
        "limit": limit if action == "open" else None,
        "final": rng.random() < finals,
    }
