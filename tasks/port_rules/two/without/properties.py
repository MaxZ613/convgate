"""What must hold for every right answer. The kinds are those of the brief:
1 a fact about the output, 2 a conserved total, 3 how the output must change when the input is changed.
"""
import copy
import json
from bisect import bisect_right

LAST = 65535
NAMES = ("tcp", "udp")


# ---- reading the input

def _protocols(rules):
    """The protocol each rule is for, with null replaced."""
    found, last = [], "any"
    for rule in rules:
        last = rule["protocol"] or last
        found.append(last)
    return found


def _end(rule):
    return rule["from"] if rule["to"] is None else rule["to"]


def _touch(rule, first, last):
    return rule["from"] <= last and first <= _end(rule)


def _share(p, q):
    return p == q or "any" in (p, q)


def _on(data, name):
    """(number, rule) of the rules that are switched on and for this protocol."""
    protocols = _protocols(data["rules"])
    return [(n, rule) for n, (rule, p) in enumerate(zip(data["rules"], protocols), 1) if rule["enabled"] and p in (name, "any")]


# ---- one output

def check(data, output):
    # Kind 1. Output: the keys and types of the form shown.
    if type(output) is not dict or set(output) != set(NAMES):
        return "the output needs exactly the keys tcp and udp"
    for name in NAMES:
        reason = _check_one(data, name, output[name])
        if reason:
            return f"{name}: {reason}"
    return None


def _check_one(data, name, part):
    # Kind 1. Output: the keys and types of the form shown.
    if type(part) is not dict or set(part) != {"open", "ranges"}:
        return "needs exactly the keys open and ranges"
    if type(part["open"]) is not int or type(part["ranges"]) is not list:
        return "open must be an integer and ranges a list"
    for row in part["ranges"]:
        if type(row) is not dict or set(row) != {"from", "to", "limit", "rule"}:
            return "a range needs exactly the keys from, to, limit and rule"
        if any(type(row[key]) is not int for key in ("from", "to", "rule")) or type(row["limit"]) not in (int, type(None)):
            return "from, to and rule must be integers, limit an integer or null"

    ranges, rules = part["ranges"], _on(data, name)
    numbers = dict(rules)
    opens = [rule for _, rule in rules if rule["action"] == "open"]
    closes = [rule for _, rule in rules if rule["action"] == "close"]
    starts = {1} | {rule["from"] for _, rule in rules} | {_end(rule) + 1 for _, rule in rules}
    ends = {LAST} | {rule["from"] - 1 for _, rule in rules} | {_end(rule) for _, rule in rules}

    before = 0
    for row in ranges:
        first, last, limit, number = row["from"], row["to"], row["limit"], row["rule"]
        # Kind 1. Output: from the lowest port to the highest, no port twice, inside 1 to 65535.
        if not before < first <= last <= LAST:
            return "the ranges are not in order, overlap or leave the ports"
        before = last
        # Kind 1. What a rule applies to: a range can only start or stop where some rule does, or at the first or last port.
        if first not in starts or last not in ends:
            return f"no rule starts or stops at an end of {first}-{last}"
        # Kind 1. Which rule decides: with default close, the first and last port of a range lie in an open rule.
        if data["default"] == "close" and not all(any(_touch(rule, p, p) for rule in opens) for p in (first, last)):
            return f"{first}-{last} has an end that no open rule applies to"
        # Kind 1. Limits: a limit is that of an open rule which applies to ports of the range.
        if limit is not None and not any(rule["limit"] == limit and _touch(rule, first, last) for rule in opens):
            return f"no open rule on {first}-{last} has the limit {limit}"
        if number == 0:
            # Kind 1. Ranges: 0 stands for the default, so the default is open, and a port no rule decides has no limit.
            if data["default"] != "open" or limit is not None:
                return f"the default can't be behind {first}-{last}"
        else:
            # Kind 1. Ranges: the rule given is an open rule, switched on, that applies to ports of the range.
            rule = numbers.get(number)
            if rule is None or rule["action"] != "open" or not _touch(rule, first, last):
                return f"rule {number} can't be behind {first}-{last}"
            # Kind 1. Limits: the lowest limit is never above that of the rule given, which was read too.
            if rule["limit"] is not None and (limit is None or limit > rule["limit"]):
                return f"the limit of {first}-{last} is above that of its rule"

    for a, b in zip(ranges, ranges[1:]):
        if a["limit"] != b["limit"]:
            continue
        # Kind 1. Ranges: neighbouring open ports with the same limit are in one range.
        if a["to"] + 1 == b["from"]:
            return f"the ranges on both sides of port {b['from']} should be one"
        # Kind 1. Ranges: a short gap stays in the list only if a rule closes a port of it, so some close rule applies there.
        if b["from"] - a["to"] - 1 <= data["max_gap"] and not any(_touch(rule, a["to"] + 1, b["from"] - 1) for rule in closes):
            return f"the short gap before port {b['from']} should be left out"

    # Kind 2. Output: `open` counts the ports of the ranges without the closed ones inside. Only ports closed by default can
    # be inside, and only if max_gap allows a gap.
    listed = _listed(part)
    if part["open"] > listed or (part["open"] < listed and (data["default"] == "open" or data["max_gap"] == 0)):
        return "open doesn't fit the ports in the ranges"
    # Kind 1. Output: each range has an open port at both ends.
    if part["open"] < sum(1 if row["from"] == row["to"] else 2 for row in ranges):
        return "fewer open ports than ends of ranges"
    # Kind 1. Which rule decides: only ports in open rules can differ from default close, only ports in close rules from open.
    if data["default"] == "close" and part["open"] > sum(_end(rule) - rule["from"] + 1 for rule in opens):
        return "more open ports than the open rules have"
    if data["default"] == "open" and LAST - part["open"] > sum(_end(rule) - rule["from"] + 1 for rule in closes):
        return "more closed ports than the close rules have"
    return None


def _listed(part):
    return sum(row["to"] - row["from"] + 1 for row in part["ranges"])


# ---- changed inputs

def changes(data, rng):
    made = [_rewritten(data, rng)]
    if len(data["rules"]) < 100:
        made.append(_appended(data, rng))
    if data["default"] == "close" and rng.random() < 0.6:
        made.append(_other_gap(data, rng))
    else:
        # Kind 3. Default: see _compare_default.
        changed = copy.deepcopy(data)
        changed["default"] = "open" if data["default"] == "close" else "close"
        made.append(("default", changed))
    return made


def compare(name, data, output, changed, changed_output):
    kind, _, details = name.partition(" ")
    if kind == "rewritten":
        return _compare_rewritten(json.loads(details), output, changed_output)
    by_kind = {"appended": _compare_appended, "default": _compare_default, "gap": _compare_gap}
    for protocol in NAMES:
        reason = by_kind[kind](protocol, data, output[protocol], changed, changed_output[protocol])
        if reason:
            return f"{kind}, {protocol}: {reason}"
    return None


# ---- the same rules written another way: the ranges stay, the numbers of the rules move along

def _rewritten(data, rng):
    changed = copy.deepcopy(data)
    # For each protocol and number: the numbers it may have become, or None if that isn't known.
    moved = {name: {n: [n] for n in range(len(data["rules"]) + 1)} for name in NAMES}
    steps = [_stretch, _stretch, _hidden, _hidden, _after_final, _switched_off, _other_switched_off, _twice, _swap, _swap,
             _swap, _split_protocol, _written_default, _last_final]
    if rng.random() < 0.25:
        steps.append(_split_ports)
    steps = [step for step in steps if rng.random() < 0.6]
    rng.shuffle(steps)
    for step in steps:
        move = step(changed, rng)
        if move:
            for name in NAMES:
                moved[name] = {n: _follow(move, name, now) for n, now in moved[name].items()}
    _spelling(changed, rng)
    mirror, exchange = rng.random() < 0.5, rng.random() < 0.5
    if mirror:
        # Kind 3. Ranges and What a rule applies to: nothing depends on the direction in which ports are counted, so port p
        # and port 65536 - p can change places.
        for rule in changed["rules"]:
            first, last = rule["from"], _end(rule)
            rule["from"], rule["to"] = LAST + 1 - last, None if rule["to"] is None else LAST + 1 - first
    if exchange:
        # Kind 3. Input: TCP and UDP follow the same rules, so exchanging them exchanges the two results.
        for rule in changed["rules"]:
            rule["protocol"] = {"tcp": "udp", "udp": "tcp"}.get(rule["protocol"], rule["protocol"])
    # Kind 3. Limits: only equality and order of limits matter, so other values in the same order replace them one by one.
    old = sorted({rule["limit"] for rule in changed["rules"] if rule["limit"] is not None})
    new = sorted(rng.sample(range(1, 1_000_001), len(old))) if rng.random() < 0.5 else old
    limits = dict(zip(old, new))
    for rule in changed["rules"]:
        rule["limit"] = limits.get(rule["limit"])
    details = {"moved": {name: [moved[name][n] for n in sorted(moved[name])] for name in NAMES},
               "mirror": mirror, "exchange": exchange, "limits": list(limits.items())}
    return "rewritten " + json.dumps(details), changed


def _follow(move, name, now):
    if now is None:
        return None
    result = set()
    for n in now:
        after = move(name, n)
        if after is None:
            return None
        result.update(after)
    return sorted(result)


def _compare_rewritten(details, output, changed_output):
    # Kind 3. The answer is the old one, with the ports, protocols, limits and numbers replaced as the input was.
    limits = {None: None, **dict(details["limits"])}
    for name in NAMES:
        other = {"tcp": "udp", "udp": "tcp"}[name] if details["exchange"] else name
        old, new = output[name], changed_output[other]
        if old["open"] != new["open"]:
            return f"rewritten, {name}: another number of open ports"
        rows = old["ranges"]
        if details["mirror"]:
            rows = [{**row, "from": LAST + 1 - row["to"], "to": LAST + 1 - row["from"]} for row in reversed(rows)]
        if [(r["from"], r["to"], limits[r["limit"]]) for r in rows] != [(r["from"], r["to"], r["limit"]) for r in new["ranges"]]:
            return f"rewritten, {name}: other ranges"
        for a, b in zip(rows, new["ranges"]):
            allowed = details["moved"][name][a["rule"]]
            if allowed is not None and b["rule"] not in allowed:
                return f"rewritten, {name}: rule {a['rule']} became rule {b['rule']}"
    return None


def _insert(rules, at, rule, rng):
    """Puts `rule` at place `at`. The other rules stay for the protocols they were for."""
    protocols = _protocols(rules)
    if at < len(rules) and rules[at]["protocol"] is None and protocols[at] != rule["protocol"]:
        rules[at]["protocol"] = protocols[at]
    rules.insert(at, rule)
    return lambda name, n: [n + 1 if n > at else n]


def _new_rule(rng, protocol, first, last, action, limit, final, enabled=True):
    return {"enabled": enabled, "protocol": protocol, "from": first, "to": last, "action": action,
            "limit": limit if action == "open" else None, "final": final}


def _some_limit(rules, rng):
    known = [rule["limit"] for rule in rules if rule["limit"] is not None]
    return rng.choice([None, 1, rng.randint(1, 1_000_000), *known])


def _some_ports(rng, first, last):
    if rng.random() < 0.5:
        return first, last
    return tuple(sorted((rng.randint(first, last), rng.randint(first, last))))


def _overruled(earlier, limit, later):
    """Whether what an earlier rule does to a port is gone once the later one is read."""
    return later == "reset" or (earlier in ("open", "close") and limit is None)


def _hidden(data, rng):
    # Kind 3. Which rule decides and Limits: an open or close rule replaces the decision before it, a reset rule cancels
    # everything before it. So a rule without a limit (before a reset rule: any rule) that isn't final has no effect if put
    # just before a rule that applies to all its ports.
    rules = data["rules"]
    places = [i for i, rule in enumerate(rules) if rule["enabled"]]
    if not places or len(rules) >= 99:
        return None
    resets = [i for i in places if rules[i]["action"] == "reset"]
    at = rng.choice(resets if resets and rng.random() < 0.5 else places)
    if rules[at]["action"] == "reset":
        action = rng.choice(["open", "close", "reset"])
        limit = _some_limit(rules, rng)
    else:
        action, limit = rng.choice(["open", "close", "close"]), None
    first, last = _some_ports(rng, rules[at]["from"], _end(rules[at]))
    return _insert(rules, at, _new_rule(rng, _protocols(rules)[at], first, last, action, limit, False), rng)


def _after_final(data, rng):
    # Kind 3. Which rule decides: after a final rule no further rules are read for its ports, so a later rule for ports of the
    # final one has no effect.
    rules = data["rules"]
    places = [i for i, rule in enumerate(rules) if rule["enabled"] and rule["final"]]
    if not places or len(rules) >= 99:
        return None
    i = rng.choice(places)
    first, last = _some_ports(rng, rules[i]["from"], _end(rules[i]))
    rule = _new_rule(rng, _protocols(rules)[i], first, last, rng.choice(["open", "open", "close", "reset"]),
                     _some_limit(rules, rng), rng.random() < 0.3)
    return _insert(rules, rng.randint(i + 1, len(rules)), rule, rng)


def _switched_off(data, rng):
    # Kind 3. Input and What a rule applies to: a rule that is switched off does nothing, but it has a number.
    rules = data["rules"]
    if len(rules) >= 99:
        return None
    first, last = _some_ports(rng, 1, LAST)
    rule = _new_rule(rng, rng.choice(["tcp", "udp", "any"]), first, last, rng.choice(["open", "close", "reset"]),
                     _some_limit(rules, rng), rng.random() < 0.5, enabled=False)
    return _insert(rules, rng.randint(0, len(rules)), rule, rng)


def _other_switched_off(data, rng):
    # Kind 3. What a rule applies to: apart from its protocol, nothing in a rule that is switched off matters.
    for rule in data["rules"]:
        if not rule["enabled"]:
            first, last = _some_ports(rng, 1, LAST)
            action = rng.choice(["open", "close", "reset"])
            rule.update(_new_rule(rng, rule["protocol"], first, last, action, _some_limit(data["rules"], rng),
                                  rng.random() < 0.5, enabled=False))
    return None


def _twice(data, rng):
    # Kind 3. Which rule decides: if a rule is listed twice in a row, the second one replaces the decision of the first, or is
    # not read if the rule is final. The lowest limit stays the same.
    rules = data["rules"]
    places = [i for i, rule in enumerate(rules) if rule["enabled"]]
    if not places or len(rules) >= 99:
        return None
    i = rng.choice(places)
    final = rules[i]["final"]
    _insert(rules, i + 1, {**rules[i], "protocol": _protocols(rules)[i]}, rng)
    return lambda name, n: [n + 1 if n > i + 1 or (n == i + 1 and not final) else n]


def _stretch(data, rng):
    # Kind 3. Which rule decides: a rule may also apply to more ports without effect, if for those ports an earlier final rule
    # keeps it from being read, or a later rule replaces or cancels all it does.
    rules, protocols = data["rules"], _protocols(data["rules"])
    choices = []
    for i, rule in enumerate(rules):
        if not rule["enabled"]:
            continue
        for k, other in enumerate(rules):
            if k == i or not other["enabled"] or protocols[k] not in ("any", protocols[i]):
                continue
            if k < i and not other["final"]:
                continue
            if k > i and (rule["final"] or not _overruled(rule["action"], rule["limit"], other["action"])):
                continue
            up = (_end(rule) + 1, _end(other)) if other["from"] <= _end(rule) + 1 <= _end(other) else None
            down = (other["from"], rule["from"] - 1) if other["from"] <= rule["from"] - 1 <= _end(other) else None
            for upwards, ports in ((True, up), (False, down)):
                if ports and not (k > i and any(
                        between["enabled"] and between["final"] and _touch(between, *ports) for between in rules[i + 1:k])):
                    choices.append((i, upwards, ports))
    if choices:
        i, upwards, (first, last) = rng.choice(choices)
        rule = rules[i]
        if upwards:
            rule["to"] = rng.choice([last, rng.randint(first, last)])
        else:
            rule["from"], rule["to"] = rng.choice([first, rng.randint(first, last)]), _end(rule)
    return None


def _swap(data, rng):
    # Kind 3. Which rule decides: two rules in a row that never apply to the same port, or of which one is switched off, can
    # change places. Ranges: the numbers matter only if both decide equally many ports of a range. Then the higher one is
    # given, so a rule given with the lower number is also given with the higher one. Rules that decide all their ports,
    # with one limit, and are for different numbers of ports never decide equally many.
    rules, protocols = data["rules"], _protocols(data["rules"])
    places, exact = [], []
    for i, (a, b) in enumerate(zip(rules, rules[1:])):
        p, q = protocols[i], protocols[i + 1]
        apart = not (a["enabled"] and b["enabled"] and _share(p, q))
        if apart or not _touch(a, b["from"], _end(b)):
            places.append(i)
            if apart or (_end(a) - a["from"] != _end(b) - b["from"] and _whole(rules, protocols, i) and _whole(rules, protocols, i + 1)):
                exact.append(i)
    if not places:
        return None
    # Prefers two open rules that touch.
    near = [i for i in places if rules[i]["action"] == rules[i + 1]["action"] == "open"
            and _touch(rules[i], rules[i + 1]["from"] - 1, _end(rules[i + 1]) + 1)]
    i = rng.choice(near if near and rng.random() < 0.8 else places)
    if i + 2 < len(rules):
        rules[i + 2]["protocol"] = protocols[i + 2]
    rules[i]["protocol"], rules[i + 1]["protocol"] = protocols[i], protocols[i + 1]
    rules[i], rules[i + 1] = rules[i + 1], rules[i]
    known = i in exact
    return lambda name, n: [i + 2] if n == i + 1 else ([i + 1] if known else [i + 1, i + 2]) if n == i + 2 else [n]


def _whole(rules, protocols, i):
    """Whether rule i surely decides all its ports, and with its own limit: the others on them are earlier, not final and
    without a limit."""
    return not any(
        other["enabled"] and k != i and _share(protocols[i], protocols[k]) and _touch(other, rules[i]["from"], _end(rules[i]))
        and (k > i or other["final"] or other["limit"] is not None)
        for k, other in enumerate(rules))


def _split_protocol(data, rng):
    # Kind 3. Input: `any` stands for both TCP and UDP, so such a rule can be written as one rule for each.
    rules, protocols = data["rules"], _protocols(data["rules"])
    places = [i for i, p in enumerate(protocols) if p == "any" and rules[i]["enabled"]]
    if not places or len(rules) >= 99:
        return None
    i = rng.choice(places)
    order = rng.sample(NAMES, 2)
    _insert(rules, i + 1, {**rules[i], "protocol": order[1]}, rng)
    rules[i]["protocol"] = order[0]
    return lambda name, n: [n + 1 if n > i + 1 or (n == i + 1 and name == order[1]) else n]


def _split_ports(data, rng):
    # Kind 3. What a rule applies to and Ranges: a rule can be written as two, for the lower and the upper part of its ports.
    # Neighbouring ports stay in one range whichever rules decide them. Another rule that decided the most still does.
    rules = data["rules"]
    places = [i for i, rule in enumerate(rules) if rule["enabled"] and rule["from"] < _end(rule)]
    if not places or len(rules) >= 99:
        return None
    i = rng.choice(places)
    first, last = rules[i]["from"], _end(rules[i])
    middle = rng.randint(first, last - 1)
    _insert(rules, i + 1, {**rules[i], "protocol": _protocols(rules)[i], "from": middle + 1}, rng)
    rules[i]["to"] = middle
    return lambda name, n: None if n == i + 1 else [n + 1 if n > i + 1 else n]


def _written_default(data, rng):
    # Kind 3. Which rule decides and Ranges: without reset rules, default open is the same as a first rule that opens all ports
    # without a limit. That rule then has the lowest number in place of 0.
    rules = data["rules"]
    if data["default"] != "open" or len(rules) >= 99 or any(rule["enabled"] and rule["action"] == "reset" for rule in rules):
        return None
    _insert(rules, 0, _new_rule(rng, "any", 1, LAST, "open", None, False), rng)
    return lambda name, n: [n + 1]


def _last_final(data, rng):
    # Kind 3. Input: `final` only keeps further rules from being read, so it has no effect if no later rule has a port of this one.
    rules, protocols = data["rules"], _protocols(data["rules"])
    for i, rule in enumerate(rules):
        if rng.random() < 0.6 and not any(
                other["enabled"] and _share(protocols[i], p) and _touch(other, rule["from"], _end(rule))
                for other, p in zip(rules[i + 1:], protocols[i + 1:])):
            rule["final"] = not rule["final"]
    return None


def _spelling(data, rng):
    # Kind 3. What a rule applies to: `to` null is the same as `to` equal to `from`, and `protocol` null the same as the
    # protocol of the rule before, or `any` for the first rule.
    before = "any"
    for rule, protocol in zip(data["rules"], _protocols(data["rules"])):
        if rng.random() < 0.5:
            if rule["protocol"] is None:
                rule["protocol"] = protocol
            elif protocol == before:
                rule["protocol"] = None
        before = protocol
        if rng.random() < 0.5 and _end(rule) == rule["from"]:
            rule["to"] = rule["from"] if rule["to"] is None else None


# ---- one more rule at the end

class _Ports:
    """What an answer says about single ports."""

    def __init__(self, part):
        self.rows = part["ranges"]
        self.starts = [row["from"] for row in self.rows]
        self.sure = part["open"] == _listed(part)  # no closed ports inside the ranges

    def row(self, port):
        i = bisect_right(self.starts, port) - 1
        return self.rows[i] if i >= 0 and port <= self.rows[i]["to"] else None

    def open(self, port):
        """True, False, or None if the answer doesn't tell."""
        row = self.row(port)
        return False if row is None else True if self.sure or port in (row["from"], row["to"]) else None

    def edges(self):
        return {p for row in self.rows for p in (row["from"] - 1, row["from"], row["to"], row["to"] + 1)}


def _appended(data, rng):
    changed = copy.deepcopy(data)
    rules = changed["rules"]
    if rng.random() < 0.45:
        first, last = 1, LAST
    else:
        edges = sorted({1, LAST + 1} | {rule["from"] for rule in rules} | {_end(rule) + 1 for rule in rules})
        a = rng.randrange(len(edges) - 1)
        b = min(len(edges) - 1, a + rng.choice([1, 1, 2, 3, 5]))
        first, last = edges[a], edges[b] - 1
    action = rng.choice(["open", "open", "open", "close", "close", "reset", "reset"])
    limit = _some_limit(rules, rng) if rng.random() < 0.6 else None
    protocol = rng.choice(["tcp", "udp", "any", "any", None])
    rules.append(_new_rule(rng, protocol, first, last, action, limit, rng.random() < 0.3))
    return "appended", changed


def _compare_appended(name, data, old, changed, new):
    rule, number = changed["rules"][-1], len(changed["rules"])
    # Kind 3. Input: a rule for the other protocol has no effect on this one.
    if _protocols(changed["rules"])[-1] not in (name, "any"):
        return None if old == new else "a rule for the other protocol had an effect"
    finals = [(r["from"], _end(r)) for _, r in _on(data, name) if r["final"]]
    first, last = rule["from"], _end(rule)
    before, after = _Ports(old), _Ports(new)
    ports = before.edges() | after.edges() | {1, LAST, first - 1, first, last, last + 1}
    ports |= {p for a, b in finals for p in (a - 1, a, b, b + 1)}
    for port in ports:
        if not 1 <= port <= LAST:
            continue
        was, now = before.open(port), after.open(port)
        was_row, now_row = before.row(port), after.row(port)
        if not first <= port <= last or any(a <= port <= b for a, b in finals):
            # Kind 3. Which rule decides: the new rule isn't read for a port it doesn't apply to, or that a final rule applies
            # to. Such a port stays as it is.
            if None not in (was, now) and was != now:
                return f"port {port} changed, but the new rule isn't read for it"
            if was and now and was_row["limit"] != now_row["limit"]:
                return f"the limit of port {port} changed, but the new rule isn't read for it"
        elif rule["action"] == "close":
            # Kind 3. Which rule decides and Ranges: a close rule read last closes the port, and a port closed by a rule is in
            # no range.
            if now_row:
                return f"port {port} is listed, but the last rule closes it"
        elif rule["action"] == "open":
            # Kind 3. Which rule decides and Limits: an open rule read last opens the port. Its limit joins those of the
            # rules read before, and the lowest counts.
            if now is False:
                return f"port {port} is closed, but the last rule opens it"
            if now_row and rule["limit"] is not None and (now_row["limit"] is None or now_row["limit"] > rule["limit"]):
                return f"the limit of port {port} is above that of the last rule"
            if was and now:
                known = [limit for limit in (was_row["limit"], rule["limit"]) if limit is not None]
                if now_row["limit"] != min(known, default=None):
                    return f"the limit of port {port} isn't the lowest of the old and the new one"
        else:
            # Kind 3. Which rule decides: after a reset rule read last, the port is as `default` says and has no limit.
            if now is not None and now != (data["default"] == "open"):
                return f"port {port} isn't as default says after a reset"
            if now and now_row["limit"] is not None:
                return f"port {port} has a limit after a reset"
    same = {(row["from"], row["to"], row["limit"]): row["rule"] for row in old["ranges"]}
    for row in new["ranges"]:
        a, b = row["from"], row["to"]
        if b < first or a > last:
            # Kind 3. Ranges: a range without a port of the new rule keeps the rule given for it.
            if before.sure and after.sure and same.get((a, b, row["limit"]), row["rule"]) != row["rule"]:
                return f"the rule of {a}-{b} changed, but the new rule isn't for its ports"
        elif first <= a and b <= last and not any(x <= b and a <= y for x, y in finals):
            # Kind 3. Ranges: if the new rule is read last for all ports of a range, it decides them all if it opens them, and
            # none of them if it is a reset rule: then the default does.
            if row["rule"] != (number if rule["action"] == "open" else 0):
                return f"rule {row['rule']} is given for {a}-{b}, but the last rule was read for all of it"
    # Kind 3. Which rule decides: an open rule read last closes no port, a close rule opens none, and only its own ports change.
    more = new["open"] - old["open"]
    if abs(more) > last - first + 1 or (rule["action"] == "open" and more < 0) or (rule["action"] == "close" and more > 0):
        return "the number of open ports can't change like that"
    return None


# ---- the other default

def _compare_default(name, data, old, changed, new):
    closed, opened = (old, new) if data["default"] == "close" else (new, old)
    less, more = _Ports(closed), _Ports(opened)
    # Kind 3. Which rule decides: the default matters only for ports that no rule decides.
    if closed["open"] > opened["open"]:
        return "fewer open ports with default open"
    for port in less.edges() | more.edges():
        if not 1 <= port <= LAST:
            continue
        a, b = less.row(port), more.row(port)
        # Kind 3. Which rule decides and Ranges: a port closed with default open is closed by a rule, so it is in no range with
        # default close either.
        if b is None and a is not None:
            return f"port {port} is closed by a rule, but listed with default close"
        # Kind 3. Limits: a port that a rule opens is open with the same limit whatever the default.
        if less.open(port) and a["limit"] != b["limit"]:
            return f"the limit of port {port} depends on the default"
        if b is not None and b["limit"] is not None and (a is None or a["limit"] != b["limit"]):
            return f"port {port} has a limit, so a rule opens it whatever the default"
    # Kind 3. Ranges: a range that rules alone open, and that is the same with both defaults, keeps the rule given for it.
    if less.sure:
        rules = {(row["from"], row["to"]): row["rule"] for row in closed["ranges"]}
        for row in opened["ranges"]:
            if rules.get((row["from"], row["to"]), row["rule"]) != row["rule"]:
                return f"the rule of {row['from']}-{row['to']} depends on the default"
    return None


# ---- another max_gap, or default close written as a rule

def _other_gap(data, rng):
    changed = copy.deepcopy(data)
    gap, rules = data["max_gap"], changed["rules"]
    if len(rules) < 100 and rng.random() < 0.4 and not any(r["enabled"] and r["action"] == "reset" for r in rules):
        # Kind 3. Ranges: without reset rules, a first rule that closes all ports changes no open port, but now a rule closes
        # every gap, so none is left out.
        _insert(rules, 0, _new_rule(rng, "any", 1, LAST, "close", None, False), rng)
    else:
        changed["max_gap"] = rng.choice([0, gap - 1, gap - 1, gap + 1]) if gap else rng.choice([1, 2, 5, LAST])
        changed["max_gap"] = min(LAST, changed["max_gap"])
        if changed["max_gap"] == gap:
            changed["max_gap"] = 0
    return "gap", changed


def _compare_gap(name, data, old, changed, new):
    added = len(changed["rules"]) - len(data["rules"])
    low, high = (0, data["max_gap"]) if added else sorted((data["max_gap"], changed["max_gap"]))
    parts, joined = (old, new) if not added and data["max_gap"] == low else (new, old)
    # Kind 2 and 3. Output: closed ports inside a range don't count, so `open` doesn't depend on which gaps are left out.
    if old["open"] != new["open"]:
        return "the number of open ports depends on the gaps left out"
    # Kind 2. Output: if a rule closes every gap, no closed port is inside a range.
    if added and _listed(new) != new["open"]:
        return "a gap closed by a rule was left out"
    # Kind 3. Ranges: a larger max_gap only joins ranges that follow each other and have the same limit. The gaps that this
    # leaves out are longer than the smaller max_gap and at most as long as the larger one.
    rows, at = parts["ranges"], 0
    for whole in joined["ranges"]:
        inside = []
        while at < len(rows) and rows[at]["to"] <= whole["to"]:
            inside.append(rows[at])
            at += 1
        if not inside or inside[0]["from"] != whole["from"] or inside[-1]["to"] != whole["to"]:
            return f"{whole['from']}-{whole['to']} isn't made of whole ranges"
        if any(row["limit"] != whole["limit"] for row in inside):
            return f"{whole['from']}-{whole['to']} joins ranges with another limit"
        gaps = [b["from"] - a["to"] - 1 for a, b in zip(inside, inside[1:])]
        if any(gap > high or (gap <= low and not added) for gap in gaps):
            return f"a gap in {whole['from']}-{whole['to']} doesn't fit max_gap"
        # Kind 3. Ranges: a rule that decides the most ports in every joined range also does so in the whole.
        winners = {row["rule"] - (added if row["rule"] and parts is new else 0) for row in inside}
        if len(winners) == 1 and winners != {whole["rule"]}:
            return f"the rule of {whole['from']}-{whole['to']} isn't that of its parts"
    return "ranges got lost" if at < len(rows) else None
