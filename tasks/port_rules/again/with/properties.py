"""Properties of a right answer. The kinds are those of the brief: 1 fact, 2 total, 3 effect of a known change."""

LAST = 65535
NAMES = ("tcp", "udp")


# ---------------------------------------------------------------- one output

def check(data, output):
    reason = _shape(output)
    if reason:
        return reason
    for name in NAMES:
        reason = _facts(data, name, output[name])
        if reason:
            return f"{name}: {reason}"
    return None


def _shape(output):
    # Kind 1. Output: exactly these keys, whole numbers, limit may be null.
    if type(output) is not dict or set(output) != set(NAMES):
        return "not the keys tcp and udp"
    for name in NAMES:
        part = output[name]
        if type(part) is not dict or set(part) != {"open", "ranges"}:
            return f"{name}: not the keys open and ranges"
        if type(part["open"]) is not int or type(part["ranges"]) is not list:
            return f"{name}: open must be a whole number and ranges a list"
        for row in part["ranges"]:
            if type(row) is not dict or set(row) != {"from", "to", "limit", "rule"}:
                return f"{name}: a range without exactly the keys from, to, limit, rule"
            if any(type(row[key]) is not int for key in ("from", "to", "rule")):
                return f"{name}: from, to and rule must be whole numbers"
            if row["limit"] is not None and type(row["limit"]) is not int:
                return f"{name}: limit must be a whole number or null"
    return None


def _facts(data, name, part):
    rows, rules = part["ranges"], data["rules"]
    # Kind 1. Output: ranges from the lowest port to the highest, ports from 1 to 65535.
    before = 0
    for row in rows:
        if not before < row["from"] <= row["to"] <= LAST:
            return "ranges overlap, are out of order or leave the ports"
        before = row["to"]
    # Kind 1. Ranges: neighbouring open ports with the same limit form one range.
    for a, b in zip(rows, rows[1:]):
        if a["to"] + 1 == b["from"] and a["limit"] == b["limit"]:
            return "two neighbouring ranges have the same limit"
    usable = {number: rule for number, rule in enumerate(rules, 1)
              if rule["enabled"] and rule["action"] == "open" and rule["protocol"] in (name, "any", None)}
    limits = {rule["limit"] for rule in usable.values()} | {None}
    for row in rows:
        # Kind 1. Limits: a limit is the limit of some open rule in the input.
        if row["limit"] not in limits:
            return "a limit that no open rule has"
        # Kind 1. Ranges: the rule is 0 for the default or the number of an open rule in the input.
        if row["rule"] == 0:
            if data["default"] != "open":
                return "rule 0, but the default is close"
            continue
        rule = usable.get(row["rule"])
        if rule is None:
            return "the rule of a range is no open rule for this protocol"
        # Kind 1. What a rule applies to: a rule that decides ports of a range applies to some of them.
        if rule["from"] > row["to"] or _end(rule) < row["from"]:
            return "the rule of a range applies to none of its ports"
        # Kind 1 (bound). Limits: the lowest limit is at most that of the deciding rule.
        if rule["limit"] is not None and (row["limit"] is None or row["limit"] > rule["limit"]):
            return "the limit is above that of the range's rule"
    listed = sum(row["to"] - row["from"] + 1 for row in rows)
    # Kind 2. Output: every open port is in a range; closed ports are only in it if short gaps closed by default exist.
    if data["max_gap"] == 0 or data["default"] == "open":
        if part["open"] != listed:
            return "open is not the number of listed ports, though no gap can be listed"
    # Kind 1 (bounds). Ranges: each range has open ports at both ends, each gap in it has at most max_gap ports.
    if not len(rows) <= part["open"] <= listed:
        return "open is out of bounds"
    if listed - part["open"] > (part["open"] - len(rows)) * data["max_gap"]:
        return "more closed ports in the ranges than gaps can hold"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [_rewritten(data, rng), _with_groups(data, rng), _moved(data, rng)]
    made.append(_closed(data, rng) if rng.random() < 0.6 or data["max_gap"] == 0 else _no_gaps(data))
    return [change for change in made if change]


def compare(name, data, output, changed, changed_output):
    for out in (output, changed_output):
        reason = _shape(out)
        if reason:
            return reason
    kind, _, rest = name.partition(" ")
    return {"rewritten": _compare_rewritten, "groups": _compare_groups, "moved": _compare_moved,
            "closed": _compare_closed, "no-gaps": _compare_no_gaps}[kind](rest, data, output, changed, changed_output)


def _end(rule):
    return rule["from"] if rule["to"] is None else rule["to"]


def _rule(action, first, last, protocol="any", limit=None, final=False, enabled=True):
    return {"enabled": enabled, "protocol": protocol, "from": first, "to": last, "action": action,
            "limit": limit, "final": final}


def _inside(rng, rule):
    """A part of the rule's ports, often all of them."""
    first, last = rule["from"], _end(rule)
    if rng.random() < 0.5:
        return first, last
    a, b = rng.randint(first, last), rng.randint(first, last)
    return min(a, b), max(a, b)


def _untouched(data):
    """Stretches (first, last) of ports to which no rule that is switched on applies, for any protocol."""
    free, start = [], 1
    for first, last in sorted((r["from"], _end(r)) for r in data["rules"] if r["enabled"]):
        if first > start:
            free.append((start, first - 1))
        start = max(start, last + 1)
    if start <= LAST:
        free.append((start, LAST))
    return free


# Kind 3: the rules are written differently or get company that must have no effect. The answer stays the same, only the
# rules have new places in the list. The name holds the new number of each old rule, for TCP and for UDP.

def _rewritten(data, rng):
    rows = []  # [rule, old number for TCP, old number for UDP]
    protocol = "any"
    spare = 100 - len(data["rules"])

    def room(chance):
        nonlocal spare
        if spare > 0 and rng.random() < chance:
            spare -= 1
            return True
        return False

    if room(0.6):
        # Which rule decides: a reset cancels what was read before it; at the front that is nothing.
        rows.append([_rule("reset", 1, LAST), None, None])
    free = _untouched(data)
    if free and room(0.7):
        # Which rule decides: `final` only ends the reading for ports the rule applies to, here one without other rules.
        port = rng.choice(rng.choice(free))
        rows.append([_rule("reset", port, port, final=True), None, None])
    chance = min(0.4, 5 / (len(data["rules"]) + 1))
    for number, old in enumerate(data["rules"], 1):
        # What a rule applies to: null stands for the protocol of the rule before, `any` for the first.
        protocol = old["protocol"] or protocol
        rule = dict(old, protocol=protocol)
        if room(chance / 2):
            # What a rule applies to: rules that are switched off do nothing.
            first = rng.randint(1, LAST)
            rows.append([_rule(rng.choice(["open", "close", "reset"]), first, rng.randint(first, LAST),
                               rng.choice(["tcp", "udp", "any"]), None, rng.random() < 0.5, False), None, None])
        if not rule["enabled"]:
            rows.append([rule, number, number])
            continue
        if room(chance):
            first, last = _inside(rng, rule)
            if rule["action"] == "reset":
                # Which rule decides: a reset cancels everything read before it, limits included.
                extra = rng.choice([_rule("open", first, last, protocol, 1), _rule("close", first, last, protocol)])
            else:
                # Which rule decides: a later open or close replaces the decision. Limits: a close between and rules
                # without a limit change nothing, nor does a limit that isn't the lowest.
                limit = None if rule["limit"] is None else min(1_000_000, rule["limit"] + rng.randint(0, 9))
                extra = rng.choice([_rule("close", first, last, protocol), _rule("open", first, last, protocol, limit)])
            rows.append([extra, None, None])
        if rule["protocol"] == "any" and room(chance):
            # Input: `any` stands for both TCP and UDP.
            pair = [[dict(rule, protocol="tcp"), number, None], [dict(rule, protocol="udp"), None, number]]
            rng.shuffle(pair)
            rows += pair
        else:
            rows.append([rule, number, number])
            if not rule["final"] and rule["action"] == "open" and room(chance):
                # Which rule decides: the last one read. Limits: the lowest of all rules read.
                limit = None if rule["limit"] is None or rng.random() < 0.5 else min(1_000_000, rule["limit"] + 7)
                rows[-1][1:] = [None, None]
                rows.append([dict(rule, limit=limit), number, number])
        if rule["final"] and room(2 * chance):
            # Which rule decides: after a final rule that applies, no further rules are read.
            first, last = _inside(rng, rule)
            action = rng.choice(["open", "close", "reset"])
            rows.append([_rule(action, first, last, protocol, 1 if action == "open" else None, rng.random() < 0.3),
                         None, None])
    rules, before = [], "any"
    for row in rows:
        rule = dict(row[0])
        # What a rule applies to: without `to`, only the port `from`.
        if rule["to"] is None:
            rule["to"] = rule["from"]
        elif rule["to"] == rule["from"]:
            rule["to"] = None
        # What a rule applies to: null stands for the protocol of the rule before, `any` for the first.
        same, before = rule["protocol"] == before, rule["protocol"]
        if same and rng.random() < 0.4:
            rule["protocol"] = None
        rules.append(rule)
    places = [{row[column]: place for place, row in enumerate(rows, 1)} for column in (1, 2)]
    numbers = [",".join(str(place[number]) for number in range(1, len(data["rules"]) + 1)) for place in places]
    return "rewritten " + ";".join(numbers), dict(data, rules=rules)


def _compare_rewritten(rest, data, output, changed, changed_output):
    # Kind 3. The rules named at each step of _rewritten: nothing changes but the numbers of the rules.
    for name, numbers in zip(NAMES, rest.split(";")):
        new = [0] + [int(number) for number in numbers.split(",") if number]
        old = output[name]
        if any(not 0 <= row["rule"] < len(new) for row in old["ranges"]):
            return f"{name}: a rule number that doesn't exist"
        if changed_output[name]["open"] != old["open"]:
            return f"{name}: open changed, though the rules mean the same"
        if changed_output[name]["ranges"] != [dict(row, rule=new[row["rule"]]) for row in old["ranges"]]:
            return f"{name}: the ranges changed, though the rules mean the same"
    return None


# Kind 3: all ports are mirrored, moved or stretched, TCP and UDP change places. The ranges follow.

def _port_map(rest):
    words = rest.split()
    scale, shift = int(words[0]), int(words[1])

    def move(first, last):
        first, last = scale * (first - 1) + 1 + shift, scale * last + shift
        return (LAST + 1 - last, LAST + 1 - first) if "mirror" in words else (first, last)

    return scale, move, "swap" in words


def _moved(data, rng):
    extra = shift = 0
    top = max((_end(rule) for rule in data["rules"]), default=1)
    if data["default"] == "close":
        fits = [k for k in (2, 3) if k * top <= LAST and k * data["max_gap"] + k - 1 <= LAST]
        scale = rng.choice(fits) if fits else 1
        extra = rng.choice([0, scale - 1])
        shift = rng.choice([0, LAST - scale * top, rng.randint(0, LAST - scale * top)])
    else:
        scale = 1
    words = [word for word in ("mirror", "swap") if rng.random() < 0.6] or ["mirror"]
    rest = " ".join([str(scale), str(shift), *words])
    _, move, swap = _port_map(rest)
    rules = []
    for rule in data["rules"]:
        first, last = move(rule["from"], _end(rule))
        rule = dict(rule, **{"from": first, "to": None if rule["to"] is None and scale == 1 else last})
        if swap:
            rule["protocol"] = {"tcp": "udp", "udp": "tcp"}.get(rule["protocol"], rule["protocol"])
        rules.append(rule)
    return "moved " + rest, dict(data, rules=rules, max_gap=scale * data["max_gap"] + extra)


def _compare_moved(rest, data, output, changed, changed_output):
    # Kind 3 (shift, scale, new order). Ranges: only sizes and neighbours count, not where the ports are. With every port
    # replaced by k ports, a gap of g ports has k*g, which is at most k*max_gap (+ k-1) just when g is at most max_gap.
    scale, move, swap = _port_map(rest)
    for name in NAMES:
        old = output[name]
        new = changed_output[{"tcp": "udp", "udp": "tcp"}[name] if swap else name]
        if new["open"] != scale * old["open"]:
            return f"{name}: open doesn't follow when the ports are moved"
        rows = []
        for row in old["ranges"]:
            first, last = move(row["from"], row["to"])
            rows.append(dict(row, **{"from": first, "to": last}))
        if new["ranges"] != sorted(rows, key=lambda row: row["from"]):
            return f"{name}: the ranges don't follow when the ports are moved"
    return None


# Kind 3: a close rule for a few ports is added at the end.

def _closed(data, rng):
    if len(data["rules"]) == 100:
        return None
    ports = [port for rule in data["rules"] if rule["enabled"]
             for port in (rule["from"] - 1, rule["from"], _end(rule), _end(rule) + 1, _end(rule) + 1)
             if 1 <= port <= LAST] or [rng.randint(1, LAST)]
    first = rng.choice(ports)
    last = min(LAST, first + rng.choice([0, 0, 0, 1, 3]))
    return "closed", dict(data, rules=[*data["rules"], _rule("close", first, last)])


def _compare_closed(rest, data, output, changed, changed_output):
    added = changed["rules"][-1]
    first, last = added["from"], added["to"]
    final = any(rule["enabled"] and rule["final"] for rule in data["rules"])
    for name in NAMES:
        old, new = output[name], changed_output[name]
        rows = [row for row in old["ranges"] if row["to"] < first or row["from"] > last]
        hit = [row for row in old["ranges"] if row not in rows]
        # Kind 3. Ranges: a gap with a port closed by a rule stays out of the list, so no range holds such a port.
        if not final and any(row["from"] <= last and row["to"] >= first for row in new["ranges"]):
            return f"{name}: a range holds a port that the last rule closes"
        # Kind 3. What a rule applies to: ranges without a port of the added rule stay as they are.
        if any(row not in new["ranges"] for row in rows):
            return f"{name}: closing ports changed a range elsewhere"
        # Kind 3. Closing opens nothing: what is new lies in the ranges that were hit, with their limits.
        for row in new["ranges"]:
            if row not in rows and not any(
                    a["from"] <= row["from"] and row["to"] <= a["to"] and a["limit"] == row["limit"] for a in hit):
                return f"{name}: closing ports made a range that wasn't there"
        # Kind 3. The outer ends of a range that was hit stay, unless they are closed.
        for row in hit:
            if row["from"] < first and all(a["from"] != row["from"] for a in new["ranges"]):
                return f"{name}: closing ports moved the start of a range"
            if row["to"] > last and all(a["to"] != row["to"] for a in new["ranges"]):
                return f"{name}: closing ports moved the end of a range"
        # Kind 3 (bounds). At most the ports of the added rule that were listed are no longer open.
        lost = sum(min(last, row["to"]) - max(first, row["from"]) + 1 for row in hit)
        if not old["open"] - lost <= new["open"] <= old["open"]:
            return f"{name}: closing ports changed open by too much"
    return None


# Kind 3: max_gap becomes 0.

def _no_gaps(data):
    return "no-gaps", dict(data, max_gap=0)


def _compare_no_gaps(rest, data, output, changed, changed_output):
    for name in NAMES:
        old, new = output[name], changed_output[name]
        # Kind 3. Output: closed ports inside a range don't count, so open doesn't depend on max_gap.
        if old["open"] != new["open"]:
            return f"{name}: open depends on max_gap"
        # Kind 3. Ranges: joining only puts whole ranges with the same limit together.
        for row in new["ranges"]:
            if not any(a["from"] <= row["from"] and row["to"] <= a["to"] and a["limit"] == row["limit"]
                       for a in old["ranges"]):
                return f"{name}: a range is lost when gaps are joined"
        if not {row["from"] for row in old["ranges"]} <= {row["from"] for row in new["ranges"]}:
            return f"{name}: a joined range starts where no range starts"
        if not {row["to"] for row in old["ranges"]} <= {row["to"] for row in new["ranges"]}:
            return f"{name}: a joined range ends where no range ends"
    return None


# Kind 3: small groups of rules are added at the end, on ports that no other rule applies to and that are too far from the
# others to be joined. Everything else stays; what the group adds is what one sentence of the spec says of it.
# A group gives its rules as (action, first, last, limit, final) and its ranges as (first, last, limit, place of the rule),
# counted from 0, all with the default `close`; with `open` they stand between two closed ports, and place None is the
# default. The last value is the number of open ports.

def _g_chain(g):
    # Ranges: gaps of at most max_gap ports are left out, each judged on its own; equal counts: the highest number.
    step = g + 1
    return ([("open", 2 * step, 2 * step, None, False), ("open", 0, 0, None, False), ("open", step, step, None, False)],
            [(0, 2 * step, None, 2)], 3)


def _g_far(g):
    # Ranges: a gap of more than max_gap ports stays.
    return ([("open", 0, 0, 5, False), ("open", g + 2, g + 2, 5, False)], [(0, 0, 5, 0), (g + 2, g + 2, 5, 1)], 2)


def _g_shut(g):
    # Ranges: a gap with a port closed by a rule stays.
    if g < 1:
        return None
    return ([("close", g, g, None, False), ("open", 0, 0, None, False), ("open", g + 1, g + 1, None, False)],
            [(0, 0, None, 1), (g + 1, g + 1, None, 2)], 2)


def _g_reset_gap(g):
    # Which rule decides: after a reset the port is as if no rule had applied, so the gap is closed by default.
    # Ranges: the rule is the one that decides the most open ports of the whole range.
    if g < 1:
        return None
    return ([("open", 0, g + 3, None, False), ("reset", 2, g + 1, None, False), ("open", g + 4, g + 6, None, False)],
            [(0, g + 6, None, 0)], 7)


def _g_most_beside_gap(g):
    # Output: closed ports inside a range don't count. Ranges: the rule decides the most open ports.
    return ([("open", g + 2, g + 4, 9, False), ("open", 0, 1, 9, False)], [(0, g + 4, 9, 0)], 5)


def _g_limits_apart(g):
    # Ranges: open ports with different limits are never in the same range; no limit counts as a limit of its own.
    step = 2 if g else 1
    return ([("open", 0, 0, 1_000_000, False), ("open", step, step, None, False), ("open", 2 * step, 2 * step, 1_000_000, False)],
            [(0, 0, 1_000_000, 0), (step, step, None, 1), (2 * step, 2 * step, 1_000_000, 2)], 3)


def _g_most(g):
    # Ranges: neighbours with the same limit form one range, whichever rules decide them; the most ports in all.
    return ([("open", 0, 6, None, False), ("open", 2, 4, None, False), ("open", 7, 7, None, False)],
            [(0, 7, None, 0)], 8)


def _g_final(g):
    # Which rule decides: after a final rule that applies to the port, no further rules are read for that port.
    return ([("open", 0, 1, 4, True), ("close", 1, 2, None, False), ("open", 0, 0, 3, False)], [(0, 1, 4, 0)], 2)


def _g_lowest(g):
    # Limits: the lowest limit of all open rules read, a close between doesn't change this.
    return ([("open", 0, 2, 6, False), ("close", 0, 2, None, False), ("open", 0, 2, 7, False),
             ("open", 1, 1, None, False)], [(0, 2, 6, 2)], 3)


def _o_equal(g):
    # Ranges: ports that no rule decides count for number 0; equal counts: the highest number.
    return ([("open", 1, 2, None, False)], [(0, 3, None, 0)], 4)


def _o_default(g):
    # Ranges: ports that no rule decides count for the default, which has the number 0.
    return ([("open", 1, 2, None, False)], [(0, 4, None, None)], 5)


def _o_reset(g):
    # Which rule decides: a reset cancels decisions and limits, the port is open by default again.
    return ([("open", 0, 1, 2, False), ("close", 2, 3, None, False), ("reset", 0, 3, None, False)],
            [(0, 3, None, None)], 4)


GROUPS = {"chain": _g_chain, "far": _g_far, "shut": _g_shut, "reset-gap": _g_reset_gap,
          "most-beside-gap": _g_most_beside_gap, "limits-apart": _g_limits_apart, "most": _g_most, "final": _g_final,
          "lowest": _g_lowest, "equal": _o_equal, "default": _o_default, "reset": _o_reset}
CLOSED = ["chain", "far", "shut", "reset-gap", "most-beside-gap", "limits-apart", "most", "final", "lowest"]
# With the default `open`, only groups that leave no port of theirs to the default, or say what the default does.
OPEN = ["most", "lowest", "equal", "default", "reset"]
WIDTHS = {"most": 8, "lowest": 3, "equal": 4, "default": 5, "reset": 4}


def _group(data, kind, base, protocol, turned, number):
    """(rules, [first, last] of its ports, ranges, open ports) of a group whose first rule gets `number`."""
    made = GROUPS[kind](data["max_gap"])
    if made is None:
        return None
    rules, rows, ports = made
    wall = data["default"] == "open"
    width = WIDTHS[kind] if wall else 1 + max(rule[2] for rule in rules)
    start = base + wall

    def place(first, last):
        return (start + width - 1 - last, start + width - 1 - first) if turned else (start + first, start + last)

    full = [_rule(action, *place(first, last), protocol, limit, final) for action, first, last, limit, final in rules]
    ranges = []
    for first, last, limit, at in rows:
        first, last = place(first, last)
        ranges.append({"from": first, "to": last, "limit": limit, "rule": 0 if at is None else number + at})
    end = start + width - 1 + wall
    if wall:
        full += [_rule("close", base, base, protocol), _rule("close", end, end, protocol)]
    return full, (base, end), sorted(ranges, key=lambda row: row["from"]), ports


def _with_groups(data, rng):
    wall = data["default"] == "open"
    kinds = list(OPEN if wall else CLOSED)
    rng.shuffle(kinds)
    apart = 0 if wall else data["max_gap"] + 1
    free = []
    for first, last in _untouched(data):
        first, last = first + (apart if first > 1 else 0), last - (apart if last < LAST else 0)
        if first <= last:
            free.append([first, last])
    rules, words = list(data["rules"]), []
    for kind in kinds:
        protocol, turned = rng.choice(["any", "any", "tcp", "udp"]), rng.random() < 0.5
        made = _group(data, kind, 1, protocol, turned, 1)
        if made is None or len(rules) + len(made[0]) > 100:
            continue
        size = made[1][1]
        fitting = [stretch for stretch in free if stretch[1] - stretch[0] + 1 >= size]
        if not fitting:
            continue
        stretch = rng.choice(fitting)
        if rng.random() < 0.5:
            base = stretch[0]
            stretch[0] += size + apart
        else:
            base = stretch[1] - size + 1
            stretch[1] -= size + apart
        rules += _group(data, kind, base, protocol, turned, len(rules) + 1)[0]
        words.append(f"{kind}:{base}:{protocol}:{int(turned)}")
    return ("groups " + " ".join(words), dict(data, rules=rules)) if words else None


def _compare_groups(rest, data, output, changed, changed_output):
    # Kind 3. The rule of the spec at each group: the group adds its ranges, all other ports stay as they were.
    number = len(data["rules"]) + 1
    groups = []
    for word in rest.split():
        kind, base, protocol, turned = word.split(":")
        made = _group(data, kind, int(base), protocol, turned == "1", number)
        number += len(made[0])
        groups.append((kind, protocol, *made[1:]))
    for name in NAMES:
        old, new = output[name], changed_output[name]
        mine = [group for group in groups if group[1] in (name, "any")]
        for kind, _, (first, last), ranges, _ in mine:
            if [row for row in new["ranges"] if row["to"] >= first and row["from"] <= last] != ranges:
                return f"{name}: the added group '{kind}' doesn't give its ranges"
        # Kind 3 (total). Output: open changes by the ports that the groups open or close.
        ports = sum(group[4] for group in mine)
        if data["default"] == "open":
            ports -= sum(last - first + 1 for _, _, (first, last), _, _ in mine)
        if new["open"] != old["open"] + ports:
            return f"{name}: open doesn't change by the ports of the added groups"
        # Kind 3. Ports of no added rule stay as they are; a range that a group stands in is cut there.
        rest_rows = [row for row in new["ranges"]
                     if not any(row["to"] >= first and row["from"] <= last for _, _, (first, last), _, _ in mine)]
        want = []
        for row in old["ranges"]:
            start, whole = row["from"], True
            for first, last in sorted(group[2] for group in mine):
                if first <= row["to"] and last >= row["from"]:
                    whole = False
                    if first > start:
                        want.append((start, first - 1, row["limit"], None))
                    start = last + 1
            if start <= row["to"]:
                want.append((start, row["to"], row["limit"], row["rule"] if whole else None))
        if len(want) != len(rest_rows) or any(
                (row["from"], row["to"], row["limit"]) != piece[:3] or piece[3] not in (None, row["rule"])
                for row, piece in zip(rest_rows, want)):
            return f"{name}: rules for other ports changed a range"
    return None
