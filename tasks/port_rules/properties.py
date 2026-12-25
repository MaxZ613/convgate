"""What must hold for any right list of open ports. No property works out which rule decides a port of `data`."""
import copy
import json

FREE = 50000  # the fence of targeted_inputs.py: from the port after it on, no rule applies
LAST = 65535


def check(data, output):
    # Kind 1, shape.
    if set(output) != {"tcp", "udp"}:
        return "the output does not have exactly the keys tcp and udp"
    for name, other in (("tcp", "udp"), ("udp", "tcp")):
        part = output[name]
        if set(part) != {"open", "ranges"} or type(part["open"]) is not int:
            return "a protocol does not have the right form"
        rules, limits = data["rules"], {rule["limit"] for rule in data["rules"]} | {None}
        size, before = 0, None
        for row in part["ranges"]:
            if set(row) != {"from", "to", "limit", "rule"} or any(type(row[k]) is not int for k in ("from", "to", "rule")):
                return "a range does not have the right form"
            # Kind 1, order and bounds: ranges lie apart, "from the lowest port to the highest".
            if not (before["to"] if before else 0) < row["from"] <= row["to"] <= LAST:
                return "the ranges overlap, are out of order or leave the ports"
            # Kind 1: neighbours with the same limit form one range.
            if before and before["to"] + 1 == row["from"] and before["limit"] == row["limit"]:
                return "two neighbouring ranges have the same limit"
            size, before = size + row["to"] - row["from"] + 1, row
            # Kind 1, names that occur: the limit is one of the input's.
            if row["limit"] not in limits or type(row["limit"]) is bool:
                return "a limit does not occur in the input"
            # Kind 1, names that occur: the rule given is an open rule that is switched on, for this protocol, with a port in
            # the range. The default has the number 0 and gives open ports only if it is `open`.
            if row["rule"] == 0:
                if data["default"] != "open":
                    return "the default is given for a range though it closes ports"
                continue
            if not 0 < row["rule"] <= len(rules):
                return "there is no rule with the number given"
            rule = rules[row["rule"] - 1]
            if not rule["enabled"] or rule["action"] != "open" or rule["protocol"] == other:
                return "the rule given for a range can't open its ports"
            if rule["from"] > row["to"] or (rule["to"] or rule["from"]) < row["from"]:
                return "the rule given for a range has no port in it"
        # Kind 2: every open port is in a range, and what a range has besides are ports closed by default.
        if part["open"] > size or part["open"] < len(part["ranges"]):
            return "the number of open ports does not fit the ranges"
        if part["open"] != size and (data["default"] == "open" or data["max_gap"] == 0):
            return "the ranges hold closed ports though no gap can have been left out"
    return None


def changes(data, rng):
    made = [("no effect", no_effect(data, rng))]
    if len(data["rules"]) < 95:
        made.append(new_number(data, rng))
    if has_free_ports(data):
        made.append(new_rules(data, rng))
    else:
        made.append(("no gaps", {**copy.deepcopy(data), "max_gap": 0}))
    return made


def protocol_of(rules, i):
    while i >= 0:
        if rules[i]["protocol"]:
            return rules[i]["protocol"]
        i -= 1
    return "any"


def no_effect(data, rng):
    """Other contents for rules that are switched off, null written out or put in, and max_gap changed where no gap can be."""
    new = copy.deepcopy(data)
    for i, rule in enumerate(new["rules"]):
        if not rule["enabled"]:
            action = rng.choice(["open", "close", "reset"])
            low = rng.randrange(1, 60000)
            rule.update({"from": low if rng.random() < 0.5 else 1, "to": rng.choice([None, LAST]), "action": action,
                         "limit": 2 if action == "open" else None, "final": rng.random() < 0.5})
        elif rule["to"] is None:
            rule["to"] = rule["from"]
        elif rule["to"] == rule["from"]:
            rule["to"] = None
        if rule["protocol"] is None:
            if rng.random() < 0.8:
                rule["protocol"] = protocol_of(data["rules"], i)
        elif rng.random() < 0.8 and protocol_of(data["rules"], i - 1) == rule["protocol"]:
            rule["protocol"] = None
    # The ends of a gap are ends of rules, so without two ends as far apart as the new size, no gap is judged otherwise
    ends = {1, LAST + 1}
    for rule in data["rules"]:
        ends |= {rule["from"], (rule["to"] or rule["from"]) + 1}
    apart = {high - low for low in ends for high in ends}
    size = data["max_gap"]
    while size + 1 not in apart and size < min(LAST, data["max_gap"] + 5):
        size += 1
    if size == data["max_gap"]:
        while size not in apart and size > max(0, data["max_gap"] - 5):
            size -= 1
    new["max_gap"] = size
    return new


def new_number(data, rng):
    """A rule put in that is switched off, without a protocol so that it hands on the one before it. And tcp and udp swapped."""
    new = copy.deepcopy(data)
    swapped = {"tcp": "udp", "udp": "tcp", "any": "any", None: None}
    for rule in new["rules"]:
        rule["protocol"] = swapped[rule["protocol"]]
    at = rng.randrange(0, len(new["rules"]) // 2 + 1)
    action = rng.choice(["open", "close", "reset"])
    new["rules"].insert(at, {"enabled": False, "protocol": None, "from": 1, "to": LAST, "action": action, "limit": None,
                             "final": rng.random() < 0.5})
    return f"new number {at + 1}", new


def has_free_ports(data):
    if not data["rules"] or data["max_gap"] > 100 or len(data["rules"]) > 60:
        return False
    fence, *rest = data["rules"]
    return fence == {"enabled": True, "protocol": "any", "from": FREE, "to": FREE, "action": "close", "limit": None,
                     "final": True} and all((rule["to"] or rule["from"]) < FREE for rule in rest if rule["enabled"])


def new_rules(data, rng):
    """Rules added on ports no other rule applies to, each block built round one sentence of the spec, with the ranges that
    the sentence gives. The blocks are kept apart by close rules. The name of the change holds the ranges."""
    new, gap, default = copy.deepcopy(data), data["max_gap"], data["default"]
    rules, ranges, opened = new["rules"], [], [0]
    protocol = rng.choice(["tcp", "udp", "any"])
    port = [FREE + 1]

    def rule(first, last, action="open", limit=None, final=False, enabled=True):
        rules.append({"enabled": enabled, "protocol": protocol if rng.random() < 0.6 else None, "from": first, "to": last,
                      "action": action, "limit": limit, "final": final})
        return len(rules)

    def expect(first, last, limit, number, closed=0):
        ranges.append({"from": first, "to": last, "limit": limit, "rule": number})
        opened[0] += last - first + 1 - closed

    # The first rule names the protocol for all that follow. With an open default, all is closed first.
    # The protocol comes from a rule that is switched off: "whether or not that rule is switched on".
    off = rule(1, LAST, "close", enabled=False, final=True)
    start = rule(FREE + 1, LAST if default == "open" else FREE + 1, "close")
    rules[off - 1]["protocol"], rules[start - 1]["protocol"] = protocol, None
    kinds = ["joined", "apart", "shut", "final", "limits", "reset", "tie", "most", "single", "both limits"]
    if default == "open":
        kinds = ["shut", "final", "limits", "reset", "tie", "most", "single", "both limits", "undecided"]
    rng.shuffle(kinds)
    for kind in kinds:
        a, n = port[0] + 1, rng.choice([2, 3, 5])
        b = a + n - 1
        if kind == "joined":  # "at most max_gap ports between them, all of them closed by `default`"
            first = rule(a, b, limit=8)
            c = b + gap + 1
            second = rule(c, c + n - 1, limit=8)
            d = c + n - 1 + gap + 1  # "a range can be joined on both sides"
            third = rule(d, d + n - 1, limit=8)
            expect(a, d + n - 1, 8, third, closed=2 * gap)
            b = d + n - 1
        elif kind == "apart":  # one port more than max_gap
            expect(a, b, None, rule(a, b))
            c = b + gap + 2
            expect(c, c + n - 1, None, rule(c, c + n - 1))
            b = c + n - 1
        elif kind == "shut":  # a gap closed by a rule stays, however short
            expect(a, b, 6, rule(a, b, limit=6))
            rule(b + 1, None, "close")
            expect(b + 2, b + 1 + n, 6, rule(b + 2, b + 1 + n, limit=6))
            b += 1 + n
        elif kind == "final":  # no further rules are read for its ports, but for the others they are
            first = rule(a, b, limit=9, final=True)
            second = rule(a, b + 2, limit=4)
            rule(a, b, "reset")
            expect(a, b, 9, first)
            expect(b + 1, b + 2, 4, second)
            b += 2
        elif kind == "limits":  # "A `close` rule read in between doesn't change this", "Rules without a limit are left out"
            rule(a, b, limit=11)
            rule(a, b, limit=20)
            rule(a, b, "close")
            expect(a, b, 11, rule(a, b))
        elif kind == "reset":  # "cancels everything the rules read before it have done for the port, limits included"
            rule(a, b, limit=2)
            rule(a, b, "reset")
            expect(a, b, 30, rule(a, b, limit=30))
        elif kind == "tie":  # "whichever rules decide them", "the one with the highest number"
            rule(a, b, limit=5)
            expect(a, b + n, 5, rule(b + 1, b + n, limit=5))
            b += n
        elif kind == "most":  # most ports, not the highest number
            first = rule(a, b + 1, limit=5)
            rule(b + 2, None, limit=5)
            expect(a, b + 2, 5, first)
            b += 2
        elif kind == "single":  # without `to` the port `from` only, and a rule that is switched off does nothing
            expect(a, a, 3, rule(a, None, limit=3))
            rule(a, b, "open", limit=1, enabled=False, final=True)
        elif kind == "both limits":  # "Open ports with different limits are never in the same range"
            expect(a, b, None, rule(a, b))
            expect(b + 1, b + n, 7, rule(b + 1, b + n, limit=7))
            b += n
        else:  # after a reset the ports are open by default again, with the number 0 and no limit
            rule(a, b, limit=2)
            rule(a, b, "reset")
            expect(a, b, None, 0)
        port[0] = b + 1
        if default == "close":
            rule(b + 1, b + 1, "close")
    return "new rules " + json.dumps([protocol, opened[0], ranges]), new


def compare(name, data, output, changed, changed_output):
    # Kind 3, no effect: rules that are switched off do nothing but hand on their protocol; `null` for protocol or `to`
    # stands for a value the spec names; max_gap decides only about gaps, and none is between the old size and the new.
    if name == "no effect":
        return None if output == changed_output else "the output changes though nothing that counts has changed"

    # Kind 3, a shift: "Rules that are switched off have a number too", so the numbers after a new one grow by 1. tcp and udp
    # follow the same rules, so with both swapped in the input they are swapped in the output.
    if name.startswith("new number "):
        at = int(name.removeprefix("new number "))
        for one, two in (("tcp", "udp"), ("udp", "tcp")):
            moved = [{**row, "rule": row["rule"] + (row["rule"] >= at)} for row in output[one]["ranges"]]
            if changed_output[two] != {"open": output[one]["open"], "ranges": moved}:
                return "a new rule that is switched off does more than move the numbers, or tcp and udp differ"
        return None

    # Kind 3: max_gap says only which gaps are listed. The open ports, the outer ends and the limits stay.
    if name == "no gaps":
        for key in output:
            was, now = output[key], changed_output[key]
            if was["open"] != now["open"]:
                return "max_gap changes the number of open ports"
            for row in now["ranges"]:
                if not any(r["from"] <= row["from"] and row["to"] <= r["to"] and r["limit"] == row["limit"]
                           for r in was["ranges"]):
                    return "without gaps left out, a range is not part of an earlier one"
            for end in ("from", "to"):
                if not {r[end] for r in was["ranges"]} <= {r[end] for r in now["ranges"]}:
                    return "the end of a range is not an open port"
        return None

    # Kind 3, items added: the new rules apply only to ports from 50001 on, where no other rule does, so all below stays and
    # above are the ranges of the new rules. Each block follows from the one sentence quoted in `new_rules`.
    protocol, opened, ranges = json.loads(name.removeprefix("new rules "))
    for key in output:
        was, now = output[key], changed_output[key]
        if protocol not in (key, "any"):
            if was != now:
                return "rules for one protocol change the other"
            continue
        below = [row for row in was["ranges"] if row["to"] < FREE]
        free = LAST - FREE if data["default"] == "open" else 0
        if now["ranges"] != below + ranges:
            return "rules on free ports do not give their ranges, or change others"
        if now["open"] != was["open"] - free + opened:
            return "rules on free ports change the number of open ports wrongly"
    return None
