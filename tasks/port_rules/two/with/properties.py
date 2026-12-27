"""Properties of right answers to port_rules. The number in brackets is the kind: 1 a fact about the output, 2 a total that is
conserved, 3 the effect of a known change of the input."""
import json

LAST = 65535
TOP_LIMIT = 1_000_000
NAMES = ("tcp", "udp")


def _protocols(rules):
    """The protocol each rule is for, with null replaced."""
    result = []
    for rule in rules:
        result.append(rule["protocol"] or (result[-1] if result else "any"))
    return result


def _end(rule):
    return rule["from"] if rule["to"] is None else rule["to"]


def _active(data, name):
    """{number: rule} of the rules that are switched on and are for this protocol."""
    protocols = _protocols(data["rules"])
    return {n: rule for n, (rule, protocol) in enumerate(zip(data["rules"], protocols), 1)
            if rule["enabled"] and protocol in (name, "any")}


def _touches(rule, first, last):
    return rule["from"] <= last and _end(rule) >= first


def _whole(value, low, high):
    return type(value) is int and low <= value <= high


def _length(ranges):
    return sum(row["to"] - row["from"] + 1 for row in ranges)


# ---------------------------------------------------------------- one output

def check(data, output):
    # (1) "Objects have exactly the keys shown."
    if type(output) is not dict or set(output) != set(NAMES):
        return "the output needs exactly the keys tcp and udp"
    for name in NAMES:
        reason = _shape(output[name]) or _facts(data, name, output[name])
        if reason:
            return f"{name}: {reason}"
    return None


def _shape(part):
    # (1) "Objects have exactly the keys shown. Numbers are integers."
    if type(part) is not dict or set(part) != {"open", "ranges"}:
        return "needs exactly the keys open and ranges"
    if not _whole(part["open"], 0, LAST) or type(part["ranges"]) is not list:
        return "open must be a number of ports and ranges a list"
    before = None
    for row in part["ranges"]:
        if type(row) is not dict or set(row) != {"from", "to", "limit", "rule"}:
            return "a range needs exactly the keys from, to, limit and rule"
        if not _whole(row["from"], 1, LAST) or not _whole(row["to"], row["from"], LAST):
            return "from and to must be ports in order"
        if row["limit"] is not None and not _whole(row["limit"], 1, TOP_LIMIT):
            return "limit must be null or a limit"
        if not _whole(row["rule"], 0, 100):
            return "rule must be a rule's number or 0"
        if before:
            # (1) "from the lowest port to the highest"
            if row["from"] <= before["to"]:
                return "ranges overlap or are out of order"
            # (1) "Neighbouring open ports of the same protocol with the same limit form one range"
            if row["from"] == before["to"] + 1 and row["limit"] == before["limit"]:
                return "two ranges with the same limit touch"
        before = row
    return None


def _facts(data, name, part):
    ranges, rules = part["ranges"], _active(data, name)
    closes = [rule for rule in rules.values() if rule["action"] == "close"]
    opens = [rule for rule in rules.values() if rule["action"] == "open"]
    length = _length(ranges)
    # (1) "The list is empty if no port is open."
    if bool(ranges) != (part["open"] > 0):
        return "ranges without open ports, or open ports without ranges"
    # (1) bounds: "Closed ports inside a listed range don't count", and each gap left out has at most max_gap ports
    if part["open"] > length:
        return "more open ports than the ranges hold"
    if length - part["open"] > data["max_gap"] * (part["open"] - len(ranges)):
        return "more closed ports in the ranges than short gaps can hold"
    # (2) only ports closed by default are left out, so without them, or with max_gap 0, the ranges hold open ports only
    if (data["max_gap"] == 0 or data["default"] == "open") and part["open"] != length:
        return "open is not the number of ports in the ranges, though no gap can be left out"
    # (1) bounds: "A port that no rule decides is open or closed as `default` says."
    if data["default"] == "close" and part["open"] > sum(_end(rule) - rule["from"] + 1 for rule in opens):
        return "more open ports than the open rules have"
    if data["default"] == "open" and part["open"] < LAST - sum(_end(rule) - rule["from"] + 1 for rule in closes):
        return "more closed ports than the close rules have"
    # (1) "A rule applies to all ports from `from` to `to`, both included": ranges begin and end where a rule does
    firsts = {1} | {rule["from"] for rule in rules.values()} | {_end(rule) + 1 for rule in rules.values()}
    lasts = {LAST} | {_end(rule) for rule in rules.values()} | {rule["from"] - 1 for rule in rules.values()}
    for row in ranges:
        if row["from"] not in firsts or row["to"] not in lasts:
            return "a range begins or ends where no rule does"
        near = [rule for rule in opens if _touches(rule, row["from"], row["to"])]
        # (1) "The rule given for a range is the one that decides the most open ports in it", the default being number 0
        if row["rule"] == 0:
            if data["default"] != "open" or row["limit"] is not None:
                return "a range counts for the default, but the default is close or the range has a limit"
        else:
            rule = rules.get(row["rule"])
            if rule is None or rule["action"] != "open" or not _touches(rule, row["from"], row["to"]):
                return "the rule of a range is not one that opens ports in it"
            # (1) bound: "the lowest limit of all `open` rules read for that port"
            if rule["limit"] is not None and (row["limit"] is None or row["limit"] > rule["limit"]):
                return "a range has a higher limit than its own rule"
        # (1) a limit is one of an open rule in the range
        if row["limit"] is not None and row["limit"] not in {rule["limit"] for rule in near}:
            return "the limit of a range is not one of an open rule in it"
    for left, right in zip(ranges, ranges[1:]):
        first, last = left["to"] + 1, right["from"] - 1
        short = left["limit"] == right["limit"] and last - first + 1 <= data["max_gap"]
        # (1) a gap stays only if it is long, lies between different limits, or a rule closes a port in it
        if first <= last and (short or data["default"] == "open"):
            if not any(_touches(rule, first, last) for rule in closes):
                return "a gap is listed that no close rule touches"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    result = [_rewritten(data, rng), _mirrored(data, rng)]
    if len(data["rules"]) <= 90:
        result.insert(1, _added(data, rng))
        others = [_reopened(data, rng), _default_as_rule(data)]
    else:
        others = []
    others.append(_other_max_gap(data, rng))
    others = [change for change in others if change]
    if others:
        result.append(rng.choice(others))
    return result


def compare(name, data, output, changed, changed_output):
    kind, _, text = name.partition(" | ")
    known = json.loads(text) if text else None
    judge = {"rewritten": _compare_rewritten, "mirrored": _compare_mirrored, "reopened": _compare_reopened,
             "default as a rule": _compare_default_as_rule, "other max_gap": _compare_max_gap}.get(kind, _compare_added)
    for protocol in NAMES:
        reason = judge(known, protocol, data, output, changed, changed_output)
        if reason:
            return f"{kind}, {protocol}: {reason}"
    return None


def _rule(protocol, first, last, action, limit=None, final=False, enabled=True):
    return {"enabled": enabled, "protocol": protocol, "from": first, "to": last, "action": action, "limit": limit,
            "final": final}


def _renumbered(part, number):
    """The same answer with other rule numbers; number(n) is the new one of rule n."""
    return {"open": part["open"], "ranges": [{**row, "rule": number(row["rule"]) if row["rule"] else 0}
                                             for row in part["ranges"]]}


# (3) The same rules written in another way, and rules added that have no effect. Only the numbers of the rules change.
def _rewritten(data, rng):
    old, protocols = data["rules"], _protocols(data["rules"])
    items = []  # [old number or None, rule with its protocol written out, whether the protocol was null]
    for number, (rule, protocol) in enumerate(zip(old, protocols), 1):
        rule = {**rule, "protocol": protocol}
        if not rule["enabled"]:
            # "Rules that are switched off do nothing else": all but the protocol may change
            rule.update({"from": 1, "to": LAST, "action": rng.choice(["open", "close"]), "limit": None, "final": True})
        elif rule["to"] is None:
            rule["to"] = rule["from"]  # "If `to` is `null`, it applies to the port `from` only"
        elif rule["to"] == rule["from"]:
            rule["to"] = None
        items.append([number, rule, old[number - 1]["protocol"] is None])
    if len(old) <= 90:
        active = [i for i, item in enumerate(items) if item[1]["enabled"]]
        both = [i for i in active if items[i][1]["protocol"] == "any"]
        if both:
            # "`any` stands for both TCP and UDP"
            i = rng.choice(both)
            number, rule, _ = items[i]
            items[i:i + 1] = [[number, {**rule, "protocol": "tcp"}, True], [number, {**rule, "protocol": "udp"}, True]]
        single = [i for i, item in enumerate(items) if item[1]["enabled"] and item[1]["protocol"] != "any"]
        if single:
            # a rule listed twice: the later one decides, or, after a `final` one, is not read
            i = rng.choice(single)
            number, rule, _ = items[i]
            copy = [None if rule["final"] else number, dict(rule), True]
            if not rule["final"]:
                items[i][0] = None
            items.insert(i + 1, copy)
        # "After a rule with `final` that applies to the port, no further rules are read for that port": a reset and final
        # rule on a port to which no other rule applies
        used = [item[1] for item in items if item[1]["enabled"]]
        ports = {port for rule in used for port in (rule["from"] - 1, _end(rule) + 1)} | {1, LAST}
        free = sorted(port for port in ports if 1 <= port <= LAST and not any(_touches(r, port, port) for r in used))
        if free:
            port = rng.choice(free)
            items.insert(rng.randint(0, min(2, len(items))), [None, _rule("any", port, port, "reset", None, True), True])
        # "A `reset` rule cancels everything the rules read before it have done for the port, limits included"
        items[:0] = [[None, _rule("any", 1, LAST, rng.choice(["open", "open", "close"])), True],
                     [None, _rule("any", 1, LAST, "reset"), True]]
        if items[0][1]["action"] == "open":
            items[0][1]["limit"] = 1
        # "Rules that are switched off have a number too", and null takes the protocol of the rule before it "whether or not
        # that rule is switched on"
        places = [i for i in range(2, len(items)) if items[i][1]["protocol"] != items[i - 1][1]["protocol"]
                  and not items[i][2]] or list(range(2, len(items) + 1))
        i = rng.choice(places)
        protocol = items[i][1]["protocol"] if i < len(items) else "any"
        items.insert(i, [None, _rule(protocol, 1, LAST, "close", None, True, False), True])
    numbers = {name: {} for name in NAMES}
    rules, before = [], "any"
    for number, (was, rule, written_out) in enumerate(items, 1):
        protocol = rule["protocol"]
        if was is not None:
            for name in NAMES:
                if protocol in (name, "any"):
                    numbers[name][was] = number
        # "If `protocol` is `null`, the rule is for the same protocol as the rule listed just before it"
        rules.append({**rule, "protocol": None if protocol == before and not written_out else protocol})
        before = protocol
    # max_gap is only about ports closed by default
    max_gap = rng.choice([0, 3, LAST]) if data["default"] == "open" else data["max_gap"]
    changed = {"rules": rules, "default": data["default"], "max_gap": max_gap}
    return "rewritten | " + json.dumps(numbers), changed


def _compare_rewritten(numbers, name, data, output, changed, changed_output):
    want = _renumbered(output[name], lambda n: numbers[name].get(str(n)))
    if changed_output[name] != want:
        return "the same rules in other words give another answer"
    return None


# (3) Ports counted from the other end, TCP and UDP exchanged, every limit raised by the same number. The answer changes
# in the same way: the spec treats both directions and both protocols alike and only asks which limit is lowest or equal.
def _mirrored(data, rng):
    limits = [rule["limit"] for rule in data["rules"] if rule["limit"] is not None]
    more = rng.randint(0, min(1000, TOP_LIMIT - max(limits, default=0)))
    swap = {"tcp": "udp", "udp": "tcp"}
    rules = [{**rule, "protocol": swap.get(rule["protocol"], rule["protocol"]),
              "from": LAST + 1 - _end(rule), "to": None if rule["to"] is None else LAST + 1 - rule["from"],
              "limit": None if rule["limit"] is None else rule["limit"] + more} for rule in data["rules"]]
    return f"mirrored | {more}", {**data, "rules": rules}


def _compare_mirrored(more, name, data, output, changed, changed_output):
    part = output[name]
    want = {"open": part["open"], "ranges": [
        {"from": LAST + 1 - row["to"], "to": LAST + 1 - row["from"],
         "limit": None if row["limit"] is None else row["limit"] + more, "rule": row["rule"]}
        for row in reversed(part["ranges"])]}
    if changed_output["udp" if name == "tcp" else "tcp"] != want:
        return "the mirrored rules don't give the mirrored answer"
    return None


# (3) Every port closed and opened again at the end of the list. "A `close` rule read in between doesn't change this" and
# "the lowest limit of all `open` rules read": what was open stays open with its limit. "The last one read decides."
def _reopened(data, rng):
    limit = rng.choice([None, None, TOP_LIMIT])
    rules = [dict(rule) for rule in data["rules"]]
    rules += [_rule("any", 1, LAST, "close"), _rule("any", 1, LAST, "open", limit)]
    return "reopened | " + json.dumps(limit), {**data, "rules": rules}


def _compare_reopened(limit, name, data, output, changed, changed_output):
    old, new = output[name], changed_output[name]
    final = any(rule["final"] for rule in _active(data, name).values())
    if new["open"] < old["open"] or not final and new["open"] != LAST:
        return "opening all ports at the end leaves ports closed"
    if not final and any(row["rule"] != len(changed["rules"]) for row in new["ranges"]):
        return "the last rule read doesn't decide"
    for row in old["ranges"]:
        allowed = {row["limit"]} if row["limit"] is not None else {None, limit} if final else {limit}
        for port in (row["from"], row["to"]):
            if not any(r["from"] <= port <= r["to"] and r["limit"] in allowed for r in new["ranges"]):
                return f"port {port} was open and doesn't keep its limit"
    return None


# (3) A first rule that does for all ports what the default does. "A port that no rule decides is open or closed as
# `default` says"; ports the default decided are now decided by rule 1. Not with a `reset`, which would cancel it.
def _default_as_rule(data):
    if any(rule["enabled"] and rule["action"] == "reset" for rule in data["rules"]):
        return None
    rules = [_rule("any", 1, LAST, data["default"])] + [dict(rule) for rule in data["rules"]]
    return "default as a rule", {**data, "rules": rules}


def _compare_default_as_rule(known, name, data, output, changed, changed_output):
    old, new = output[name], changed_output[name]
    if new["open"] != old["open"]:
        return "the number of open ports changes"
    if data["default"] == "open":
        want = [{**row, "rule": row["rule"] + 1} for row in old["ranges"]]
        return None if new["ranges"] == want else "more changes than the rule numbers"
    # a gap may only be left out if none of its ports is closed by a rule
    if _length(new["ranges"]) != new["open"]:
        return "a gap closed by a rule is left out"
    return _coarser(new["ranges"], old["ranges"], 0, data["max_gap"], 1)


# (3) Another max_gap: the same open ports, and only gaps between the two sizes appear or disappear.
def _other_max_gap(data, rng):
    if data["default"] == "open":
        return None
    ends = sorted({port for rule in data["rules"] if rule["enabled"] for port in (rule["from"], _end(rule))})
    sizes = {b - a - 1 for a, b in zip(ends, ends[1:])} | {b - a - 2 for a, b in zip(ends, ends[1:])}
    sizes = sorted(size for size in sizes if size > 0 and size != data["max_gap"])
    if data["max_gap"] and (not sizes or rng.random() < 0.6):
        return "other max_gap", {**data, "max_gap": 0}
    return ("other max_gap", {**data, "max_gap": rng.choice(sizes)}) if sizes else None


def _compare_max_gap(known, name, data, output, changed, changed_output):
    if output[name]["open"] != changed_output[name]["open"]:
        return "the number of open ports changes"
    (low, fine), (high, coarse) = sorted([(data["max_gap"], output[name]["ranges"]),
                                          (changed["max_gap"], changed_output[name]["ranges"])], key=lambda pair: pair[0])
    return _coarser(fine, coarse, low, high, 0)


def _coarser(fine, coarse, low, high, shift):
    """Whether the coarse ranges are the fine ones with some gaps of low + 1 to high ports left out."""
    at = 0
    for row in coarse:
        inside = []
        while at < len(fine) and fine[at]["to"] <= row["to"]:
            inside.append(fine[at])
            at += 1
        if not inside or inside[0]["from"] != row["from"] or inside[-1]["to"] != row["to"]:
            return "the ranges don't begin and end at the same ports"
        if any(part["limit"] != row["limit"] for part in inside):
            return "ranges with different limits are joined"
        if any(not low < b["from"] - a["to"] - 1 <= high for a, b in zip(inside, inside[1:])):
            return "a gap of the wrong size is left out"
        # the rule with the most ports in every part has the most in the whole
        if len({part["rule"] for part in inside}) == 1 and inside[0]["rule"] != row["rule"] + shift:
            return "the parts of a range all have another rule"
    return "a range is missing" if at < len(fine) else None


# (3) A few rules put in front of the list that settle a stretch of ports by themselves: after a `final` rule "no further rules
# are read for that port". The ports outside keep what they had, and the rules there get higher numbers.
def _added(data, rng):
    kinds = [_shared, _shared, _limited]
    if data["default"] == "open":
        kinds += [_beside_default] * 2
    elif data["max_gap"] <= 20000:
        kinds += [_around_gaps] * 3
    kind, rules, ranges, count, width = rng.choice(kinds)(data, rng)
    edges = [port for rule in data["rules"] for port in (rule["from"], _end(rule))] or [1]
    first = min(max(rng.choice(edges) - rng.randint(0, width), 1), LAST + 1 - width)
    last = first + width - 1
    for row in (*rules, *ranges):
        row["from"] += first
        row["to"] += first
    name = rng.choice(["any", *NAMES])
    # a rule closes the port on each side, so that the stretch touches nothing
    rules += [_rule(name, port, port, "close", None, True) for port in (first - 1, last + 1) if 1 <= port <= LAST]
    for rule in rules:
        rule["protocol"] = name
    old = [dict(rule) for rule in data["rules"]]
    if old and old[0]["protocol"] is None:
        old[0]["protocol"] = "any"
    known = {"protocol": name, "first": max(1, first - 1), "last": min(LAST, last + 1), "rules": len(rules),
             "open": count, "ranges": ranges}
    return f"{kind} | {json.dumps(known)}", {**data, "rules": rules + old}


def _compare_added(known, name, data, output, changed, changed_output):
    old, new = _renumbered(output[name], lambda n: n + known["rules"]), changed_output[name]
    if known["protocol"] not in (name, "any"):
        return None if new == old else "rules for the other protocol change more than the numbers"
    first, last = known["first"], known["last"]
    if [row for row in new["ranges"] if row["to"] >= first and row["from"] <= last] != known["ranges"]:
        return "the added rules don't have their effect"
    if not old["open"] - (last - first + 1) <= new["open"] - known["open"] <= old["open"]:
        return "the number of open ports changes too much"
    for row in old["ranges"]:
        if (row["to"] < first or row["from"] > last) and row not in new["ranges"]:
            return "a range away from the added rules changes"
        if row["from"] < first and not any(r["from"] == row["from"] and r["limit"] == row["limit"] for r in new["ranges"]):
            return "a range no longer begins where it did"
        if row["to"] > last and not any(r["to"] == row["to"] and r["limit"] == row["limit"] for r in new["ranges"]):
            return "a range no longer ends where it did"
    return None


def _piece(first, last, limit, rule):
    return {"from": first, "to": last, "limit": limit, "rule": rule}


# (3) Two rules open neighbouring ports with one limit: one range, "whichever rules decide them", for the rule with the most
# ports. "If several rules decide equally many, it is the one with the highest number."
def _shared(data, rng):
    size, limit = rng.randint(1, 6), rng.choice([None, 7])
    more = rng.choice([0, 0, 1])  # ports that rule 1 has more than rule 2
    one, two = (0, size + more - 1), (size + more, 2 * size + more - 1)
    if rng.random() < 0.5:
        one, two = (size, 2 * size + more - 1), (0, size - 1)
    width = 2 * size + more
    rules = [_rule("any", *one, "open", limit, True), _rule("any", *two, "open", limit, True)]
    return "two rules side by side", rules, [_piece(0, width - 1, limit, 1 if more else 2)], width, width


# (3) Open with two limits, closed, opened without a limit: "the lowest limit of all `open` rules read for that port", and
# "a `close` rule read in between doesn't change this". Beside it a port with another limit: "never in the same range".
def _limited(data, rng):
    size, low = rng.randint(1, 6), rng.randint(2, 50)
    limits = [low, low + rng.randint(1, 9)]
    rng.shuffle(limits)
    rules = [_rule("any", 0, size - 1, "open", limits[0]), _rule("any", 0, size - 1, "open", limits[1]),
             _rule("any", 0, size - 1, "close"), _rule("any", 0, size - 1, "open", None, True),
             _rule("any", size, size, "open", low + 10, True)]
    return "limits", rules, [_piece(0, size - 1, low, 4), _piece(size, size, low + 10, 5)], size + 1, size + 1


# (3) Ports left to an open default beside ports that a rule opens: "Open ports that no rule decides count for the default,
# which has the number 0", and equal numbers go to the highest.
def _beside_default(data, rng):
    size, more = rng.randint(1, 6), rng.choice([0, 0, 1])
    rules = [_rule("any", 0, size + more - 1, "reset", None, True),
             _rule("any", size + more, 2 * size + more - 1, "open", None, True)]
    width = 2 * size + more
    return "beside the default", rules, [_piece(0, width - 1, None, 0 if more else 2)], width, width


# (3) Three pieces with one limit and two gaps closed by default. "At most `max_gap` ports between them" are left out, one more
# port or a port closed by a rule keeps the gap, and "each gap is judged on its own".
def _around_gaps(data, rng):
    limit, gap = rng.choice([None, 7]), data["max_gap"]
    kept = rng.choice(["none", "none", "long", "closed"]) if gap else "long"
    second = gap + 1 if kept == "long" else gap
    first = gap or 1
    a, b = 1 + first, 1 + first + 2 + second  # first ports of the second and the third piece; they have 1, 2 and 2 ports
    rules = [_rule("any", 0, 0, "open", limit, True), _rule("any", b, b + 1, "open", limit, True),
             _rule("any", a, a + 1, "open", limit, True)]
    if kept == "closed":
        port = rng.randint(a + 2, b - 1)
        rules.append(_rule("any", port, port, "close", None, True))
    rules.append(_rule("any", 1, b - 1, "reset", None, True))
    if not gap:
        ranges = [_piece(0, 0, limit, 1), _piece(a, a + 1, limit, 3), _piece(b, b + 1, limit, 2)]
    elif kept == "none":
        ranges = [_piece(0, b + 1, limit, 3)]
    else:
        ranges = [_piece(0, a + 1, limit, 3), _piece(b, b + 1, limit, 2)]
    return "pieces with gaps", rules, ranges, 5, b + 2
