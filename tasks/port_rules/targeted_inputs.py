"""A few groups of rules on nearby ports, each group built round one rule of the spec (gaps at and next to max_gap, final, reset,
limits, ties between rules), among rules that are switched off, have no protocol or have no `to`. Half of the inputs leave
the ports from 50000 on free behind a final close rule, where properties.py puts rules of its own."""


def generate(rng):
    default = rng.choice(["close", "close", "close", "open", "open"])
    gap = rng.choice([0, 1, 2, 3, 5, 8, 20])
    limits = rng.choice([[None, 5, 9], [None, 7], [3, 4, 100], [None, None, 1000000, 1]])
    rules = []

    def add(first, last, action="open", limit="any", final=False, protocol=None, enabled=True):
        if limit == "any":
            limit = rng.choice(limits)
        if last == first and rng.random() < 0.75:
            last = None
        rules.append({"enabled": enabled, "protocol": protocol, "from": first, "to": last, "action": action,
                      "limit": limit if action == "open" else None, "final": final})

    fenced = rng.random() < 0.65
    if fenced:
        add(50000, 50000, "close", final=True, protocol="any")
        rules[0]["to"] = 50000
    at = rng.choice([1, 1, 20, 100, 1000])
    for _ in range(rng.choice([2, 3, 4, 5])):
        length = rng.choice([1, 2, 3, 6, 10])
        limit = rng.choice(limits)
        often = ["gap", "gap", "gap"] if default == "close" else ["gap", "reset", "reset", "reset"]
        kind = rng.choice([*often, "final", "reset", "limits", "tie", "free"])
        a, b = at, at + length - 1
        begin = len(rules)
        if kind == "gap":  # two or three ranges with gaps near max_gap, now and then with a rule in the gap
            for _ in range(rng.choice([2, 2, 3])):
                add(a, b, limit=limit if rng.random() < 0.85 else "any")
                wide = max(0, gap + rng.choice([0, 0, 0, 1, -1]))
                if default == "open":
                    wide = max(wide, 1)
                    add(b + 1, b + wide, "close")
                elif wide and rng.random() < 0.25:
                    add(b + rng.randrange(1, wide + 1), b + wide, "close")
                a = b + wide + 1
                b = a + rng.choice([length, 1, 2, 4]) - 1
        elif kind == "final":  # later rules reach over a final one, and beyond it
            add(a, b, rng.choice(["open", "close", "reset"]), final=True)
            b += rng.choice([1, 4])
            add(max(1, a - 2), b, rng.choice(["open", "close"]))
        elif kind == "reset":
            if default == "open" and rng.random() < 0.7:  # shut on both sides, so that the reset ports are a range of their own
                add(a, a, "close")
                add(b + 2, b + 5, "close")
                a, b = a + 1, b + 1
            add(a, b + 4) if rng.random() < 0.6 else add(a, b)
            add(a + rng.choice([0, 1]), b + rng.choice([1, 2]), "reset", final=rng.random() < 0.15)
            b += 4
            if rng.random() < 0.4:
                add(a, b - rng.choice([0, 1, 4]))
        elif kind == "limits":  # the lowest limit stays through a close rule and through a rule without a limit
            add(a, b, limit=rng.choice([5, 9, 4]))
            if rng.random() < 0.5:
                add(a, b, "close")
            add(a, b + rng.choice([0, 2]), limit=rng.choice([None, None, 7, 100]))
            b += 2
        elif kind == "tie":  # neighbours decided by several rules, equally many ports or nearly so
            for _ in range(rng.choice([2, 3])):
                add(a, b, limit=limit)
                a, b = b + 1, b + max(1, length + rng.choice([0, 0, 0, 1, -1]))
            order = rules[begin:]
            rng.shuffle(order)
            rules[begin:] = order
        else:
            add(a, b + rng.choice([0, 3]), rng.choice(["open", "open", "close"]), final=rng.random() < 0.1)
            b += 3
        at = max(at, b) + rng.choice([1, 2, gap + 1, gap + 2, 40, 1000])
    if rng.random() < 0.15:
        add(65535 if not fenced else 49999, 65535 if not fenced else 49999)
    if rng.random() < 0.15:
        add(1, rng.choice([1, 30, 49999]), rng.choice(["open", "close", "reset"]))

    # Protocols, mostly shared by neighbours, and rules that are switched off
    protocol = rng.choice(["tcp", "udp", "any"])
    for rule in rules[1:] if fenced else rules:
        if rng.random() < 0.18:
            protocol = rng.choice(["tcp", "udp", "any"])
        rule["protocol"] = protocol
    follow = []
    for _ in range(rng.choice([0, 1, 2, 3, 4])):
        low = rng.randrange(1, max(2, min(at, 49000)))
        off = {"enabled": False, "protocol": rng.choice(["tcp", "udp", "any"]), "from": low, "to": low + rng.choice([0, 5, 50]),
               "action": rng.choice(["open", "close", "reset"]), "limit": None, "final": rng.random() < 0.4}
        rules.insert(rng.randrange(1 if fenced else 0, len(rules) + 1), off)
        follow.append(off)
    for i, rule in enumerate(rules):
        after_off = i > 0 and any(rules[i - 1] is off for off in follow)  # it takes the protocol of a rule switched off
        if not (fenced and i == 0) and rng.random() < (0.65 if after_off else 0.25):
            rule["protocol"] = None
    return {"rules": rules, "default": default, "max_gap": gap if rng.random() < 0.95 else 65535}
