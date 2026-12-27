"""What every right answer must satisfy. Each property names its kind (1 fact or bound, 2 conserved total, 3 known effect of
a change) and the rule of spec.md behind it."""
from itertools import pairwise

LAST_PORT = 65535
TOP_LIMIT = 1_000_000
MOST_RULES = 100
NAMES = ("tcp", "udp")
OTHER = {"tcp": "udp", "udp": "tcp", "any": "any"}


def _last(rule):
    return rule["from"] if rule["to"] is None else rule["to"]


def _overlap(rule, first, last):
    """How many of the ports first to last the rule is for."""
    return max(0, min(last, _last(rule)) - max(first, rule["from"]) + 1)


def _whole(value, low, high):
    return type(value) is int and low <= value <= high


def _no_gaps_inside(data):
    """Whether no listed range can include a closed port: nothing is closed by default, or no gap is short enough."""
    return data["default"] == "open" or data["max_gap"] == 0


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1, Output: exactly the keys shown.
    if type(output) is not dict or set(output) != set(NAMES):
        return "the output needs exactly the keys tcp and udp"
    for name in NAMES:
        reason = _check_protocol(data, name, output[name])
        if reason:
            return f"{name}: {reason}"
    return None


def _check_protocol(data, name, result):
    # Kind 1, Output: keys, integers, ports from 1 to 65535, limits from 1 to 1,000,000, rule numbers that exist.
    if type(result) is not dict or set(result) != {"open", "ranges"}:
        return "needs exactly the keys open and ranges"
    if not _whole(result["open"], 0, LAST_PORT) or type(result["ranges"]) is not list:
        return "open must be a number of ports and ranges a list"
    rules, ranges = data["rules"], result["ranges"]
    for row in ranges:
        if type(row) is not dict or set(row) != {"from", "to", "limit", "rule"}:
            return "a range needs exactly the keys from, to, limit and rule"
        if not _whole(row["from"], 1, LAST_PORT) or not _whole(row["to"], row["from"], LAST_PORT):
            return f"{row}: not a range of ports"
        if row["limit"] is not None and not _whole(row["limit"], 1, TOP_LIMIT):
            return f"{row}: not a limit"
        if not _whole(row["rule"], 0, len(rules)):
            return f"{row}: no such rule"

    active = [(number, rule) for number, rule in enumerate(rules, 1)
              if rule["enabled"] and rule["protocol"] != OTHER[name]]
    for row in ranges:
        reason = _check_range(data, active, row)
        if reason:
            return f"{row}: {reason}"

    for a, b in pairwise(ranges):
        # Kind 1, Output: from the lowest port to the highest, no port twice.
        if b["from"] <= a["to"]:
            return f"{a} and {b} are not in order"
        gap = b["from"] - a["to"] - 1
        if a["limit"] == b["limit"]:
            # Kind 1, Ranges: neighbouring open ports with the same limit form one range.
            if gap == 0:
                return f"{a} and {b} are one range"
            # Kind 1, Ranges: a short gap between ranges with the same limit is only listed if a rule closes a port in it.
            if gap <= data["max_gap"] and not any(
                    rule["action"] == "close" and _overlap(rule, a["to"] + 1, b["from"] - 1) for _, rule in active):
                return f"no rule closes a port between {a} and {b}"

    listed = sum(row["to"] - row["from"] + 1 for row in ranges)
    # Kind 2, Output: the listed ports are the open ones and the closed ones inside a range.
    if _no_gaps_inside(data) and result["open"] != listed:
        return f"open is {result['open']}, but the ranges have {listed} ports, none of them closed"
    # Kind 1, Output: bounds of the same total. Each closed gap inside a range has open ports on both sides.
    if not len(ranges) <= result["open"] <= listed:
        return f"open can't be {result['open']} with {len(ranges)} ranges of {listed} ports"
    if listed - result["open"] > data["max_gap"] * (result["open"] - len(ranges)):
        return f"the ranges have more closed ports than gaps of at most {data['max_gap']} allow"
    return None


def _check_range(data, active, row):
    first, last, limit = row["from"], row["to"], row["limit"]
    # Kind 1, What a rule applies to: a range can only begin and end where some rule does, or at the first or last port.
    if first != 1 and not any(first in (rule["from"], _last(rule) + 1) for _, rule in active):
        return "no rule begins or ends where the range begins"
    if last != LAST_PORT and not any(last in (rule["from"] - 1, _last(rule)) for _, rule in active):
        return "no rule begins or ends where the range ends"
    openers = {number: rule for number, rule in active if rule["action"] == "open" and _overlap(rule, first, last)}
    # Kind 1, Limits: the limit is one that an open rule for ports of the range has.
    if limit is not None and limit not in [rule["limit"] for rule in openers.values()]:
        return "no open rule there has this limit"
    # Kind 1, Ranges: the rule is a switched-on open rule for ports of the range, or 0 if ports are open by default.
    if row["rule"] == 0:
        if data["default"] != "open":
            return "no port is open by default"
    elif row["rule"] not in openers:
        return "this rule opens no port of the range"
    # Kind 1, Limits: the limit is at most that of a rule read for a port of the range.
    elif (own := openers[row["rule"]]["limit"]) is not None and (limit is None or limit > own):
        return f"the limit is above the {own} of its rule"
    # Kind 1, Ranges: a bound. The rule with the most ports has at least an equal part of them.
    if row["rule"] and _no_gaps_inside(data):
        deciders = len(openers) + (data["default"] == "open")
        if _overlap(openers[row["rule"]], first, last) * deciders < last - first + 1:
            return "the rule is for too few ports of the range to decide the most"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [("rewritten", _rewritten(data)[0])]
    if spelled := _spelled_out(data):
        made.append(("default as rules", spelled[0]))
    if ports := _ports_first(data, rng):
        made.append(("ports decided first", ports))
    swapped, pairs, late = _swapped(data)
    if pairs or late:
        made.append(("rules swapped", swapped))
    return made


def compare(name, data, output, changed, changed_output):
    how = {"rewritten": _compare_rewritten, "default as rules": _compare_spelled_out,
           "ports decided first": _compare_ports_first, "rules swapped": _compare_swapped}[name]
    reason = how(data, output, changed, changed_output)
    return f"{name}: {reason}" if reason else None


def _explicit(rules):
    """Copies of the rules with the protocol and last port written out."""
    # Kind 3, What a rule applies to: null stands for the protocol of the rule before, or any, and for the port `from`.
    # Writing that out has no effect.
    protocol, result = "any", []
    for rule in rules:
        protocol = rule["protocol"] or protocol
        result.append({**rule, "protocol": protocol, "to": _last(rule)})
    return result


def _new(rule, action, limit=None, final=False):
    """Another switched-on rule for the same protocol and ports."""
    return {**rule, "enabled": True, "action": action, "limit": limit, "final": final}


EVERYWHERE = {"enabled": True, "protocol": "any", "from": 1, "to": LAST_PORT, "action": "reset", "limit": None,
              "final": False}


def _rewritten(data):
    """The same rules in other words, with ports counted from the other end and TCP and UDP exchanged. Also where each
    rule went: {protocol before: {number before: number after}}."""
    rules = _explicit(data["rules"])
    spare = MOST_RULES - len(rules)
    result, numbers = [], {name: {0: 0} for name in NAMES}
    # Kind 3, Which rule decides: a reset cancels what the rules before it did, limits included, so these have no effect.
    # Kind 3, Input: a rule that is switched off does nothing but have a number.
    front = [{**_new(EVERYWHERE, "close", final=True), "enabled": False}, _new(EVERYWHERE, "open", 1), EVERYWHERE]
    if spare >= len(front):
        result += front
        spare -= len(front)
    for number, rule in enumerate(rules, 1):
        group, place = _in_other_words(number, rule)
        if len(group) - 1 > spare:
            group, place = [rule], {"tcp": 0, "udp": 0}
        spare -= len(group) - 1
        for name in NAMES:
            numbers[name][number] = len(result) + place[name] + 1
        result += group
    # Kind 3, a new order: nothing in the spec depends on the direction of the ports or on which protocol is which.
    result = [{**rule, "protocol": OTHER[rule["protocol"]], "from": LAST_PORT + 1 - rule["to"],
               "to": LAST_PORT + 1 - rule["from"]} for rule in result]
    return {**data, "rules": result}, numbers


def _in_other_words(number, rule):
    """Rules that do together what `rule` does, and the place among them of the one that decides, for each protocol."""
    action, limit, final = rule["action"], rule["limit"], rule["final"]
    if not rule["enabled"]:
        # Kind 3, What a rule applies to: a rule that is switched off does nothing, whatever it says.
        group = [{**_new(rule, "open", 1, True), "from": 1, "to": LAST_PORT, "enabled": False}]
    elif rule["protocol"] == "any" and number % 3 == 0:
        # Kind 3, Input: any stands for both TCP and UDP.
        return [{**rule, "protocol": "tcp"}, {**rule, "protocol": "udp"}], {"tcp": 0, "udp": 1}
    elif action == "reset":
        # Kind 3, Which rule decides: a reset cancels the rule before it, its limit included.
        group = [_new(rule, "open", 1), rule]
    elif action == "close":
        # Kind 3, Which rule decides: a close rule replaces the decision before it. An open rule without limit adds none.
        group = [_new(rule, "open"), rule]
    else:
        higher = None if limit is None else min(TOP_LIMIT, limit + number)
        if number % 2:
            # Kind 3, Limits: the lowest limit counts, a rule without limit is left out, and a close rule in between
            # changes nothing. The last rule decides.
            group = [_new(rule, "open", limit), _new(rule, "close"), _new(rule, "open", higher if number % 4 == 1 else None, final)]
        else:
            # Kind 3, Limits: the lowest limit counts, so a higher one read before has no effect.
            group = [_new(rule, "open", higher), rule]
    place = len(group) - 1
    if rule["enabled"] and final:
        # Kind 3, Which rule decides: after a final rule no further rules are read for its ports.
        group.append(_new(rule, *[("open", 1), ("close",), ("reset",)][number % 3]))
    return group, {"tcp": place, "udp": place}


def _compare_rewritten(data, output, changed, changed_output):
    # Kind 3: no effect but the new numbers, the ports counted from the other end and the exchanged protocols.
    numbers = _rewritten(data)[1]
    for name in NAMES:
        old, new = output[name], changed_output[OTHER[name]]
        if new["open"] != old["open"]:
            return f"{name}: open went from {old['open']} to {new['open']}"
        moved = [{"from": LAST_PORT + 1 - row["to"], "to": LAST_PORT + 1 - row["from"], "limit": row["limit"],
                  "rule": numbers[name][row["rule"]]} for row in reversed(old["ranges"])]
        if new["ranges"] != moved:
            return f"{name}: the ranges are not the same ones"
    return None


def _spelled_out(data):
    """The default written as a rule at the front and after each reset. Also {number before: number after}. None if that
    makes too many rules."""
    action = data["default"]
    result, numbers = [_new(EVERYWHERE, action)], {0: 1}
    for number, rule in enumerate(_explicit(data["rules"]), 1):
        numbers[number] = len(result) + 1
        if rule["enabled"] and rule["action"] == "reset":
            result += [{**rule, "final": False}, _new(rule, action, final=rule["final"])]
        else:
            result.append(rule)
    if len(result) > MOST_RULES:
        return None
    return {"rules": result, "default": "close", "max_gap": LAST_PORT}, numbers


def _compare_spelled_out(data, output, changed, changed_output):
    # Kind 3, Which rule decides: the ports that no rule decided are open or closed as before, now by a rule.
    # Kind 3, Ranges: a gap that a rule closes is never left out, however short. So only the joined ranges fall apart.
    numbers = _spelled_out(data)[1]
    resets = any(rule["enabled"] and rule["action"] == "reset" for rule in data["rules"])
    for name in NAMES:
        old, new = output[name], changed_output[name]
        if new["open"] != old["open"]:
            return f"{name}: open went from {old['open']} to {new['open']}"
        # Kind 2, Output: with no closed port inside a range, the ranges have as many ports as are open.
        if sum(row["to"] - row["from"] + 1 for row in new["ranges"]) != new["open"]:
            return f"{name}: a range includes ports that a rule closes"
        left = list(new["ranges"])
        for row in old["ranges"]:
            parts = []
            while left and left[0]["to"] <= row["to"]:
                parts.append(left.pop(0))
            if not parts or parts[0]["from"] != row["from"] or parts[-1]["to"] != row["to"]:
                return f"{name}: {row} has other ends"
            if any(part["limit"] != row["limit"] for part in parts):
                return f"{name}: {row} has parts with another limit"
            if len(parts) > 1 and _no_gaps_inside(data):
                return f"{name}: {row} fell apart"
            if any(b["from"] - a["to"] - 1 > data["max_gap"] for a, b in pairwise(parts)):
                return f"{name}: {row} includes a gap above max_gap"
            # Kind 3, Ranges: a rule that decides the most ports in every part does so in the whole range.
            deciders = {part["rule"] for part in parts}
            if len(deciders) == 1 and (data["default"] == "close" or not resets) and deciders != {numbers[row["rule"]]}:
                return f"{name}: {row} has another rule than its parts"
        if left:
            return f"{name}: {left[0]} is new"
    return None


def _ports_first(data, rng):
    """Up to eight final rules at the front, each for one port: closed, or open with a limit that no other rule has."""
    room = MOST_RULES - len(data["rules"])
    near = {port for rule in data["rules"] if rule["enabled"]
            for port in (rule["from"] - 1, rule["from"], _last(rule), _last(rule) + 1) if 1 <= port <= LAST_PORT}
    ports = rng.sample(sorted(near), min(8, room, len(near)))
    used, front = {rule["limit"] for rule in data["rules"]}, []
    for port in ports:
        rule = {**EVERYWHERE, "from": port, "to": port, "action": "close", "final": True}
        if rng.random() < 0.4:
            limit = rng.randint(1, 1000)
            while limit in used:
                limit += 1
            used.add(limit)
            rule.update(action="open", limit=limit)
        front.append(rule)
    return {**data, "rules": front + [dict(rule) for rule in data["rules"]]} if front else None


def _compare_ports_first(data, output, changed, changed_output):
    # Kind 3, Which rule decides: after a final rule nothing else is read for its port, and other ports don't change.
    added = len(changed["rules"]) - len(data["rules"])
    front = {rule["from"]: (number, rule) for number, rule in enumerate(changed["rules"][:added], 1)}
    singles = [{"from": port, "to": port, "limit": rule["limit"], "rule": number}
               for port, (number, rule) in front.items() if rule["action"] == "open"]
    for name in NAMES:
        old, new = output[name], changed_output[name]
        # Kind 3, Ranges: open ports with different limits are never in the same range, so such a port stands alone.
        for row in singles:
            if row not in new["ranges"]:
                return f"{name}: {row} is missing"
        rest = [row for row in new["ranges"] if row not in singles]
        # Kind 3, Ranges: a gap with a port that a rule closes is not left out.
        for row in rest:
            if any(row["from"] <= port <= row["to"] for port in front):
                return f"{name}: {row} includes a port that is closed or has another limit"
        # Kind 3, Output: open changes by these ports only.
        inside = sum(row["from"] <= port <= row["to"] for port in front for row in old["ranges"])
        lost = old["open"] + len(singles) - new["open"]
        if not (inside if _no_gaps_inside(data) else 0) <= lost <= inside:
            return f"{name}: open went from {old['open']} to {new['open']}"
        for row in old["ranges"]:
            cuts = sorted(port for port in front if row["from"] <= port <= row["to"])
            parts = [part for part in rest if row["from"] <= part["from"] and part["to"] <= row["to"]]
            rest = [part for part in rest if part not in parts]
            if not cuts:
                if parts != [{**row, "rule": row["rule"] and row["rule"] + added}]:
                    return f"{name}: {row} changed, though none of the ports is in it"
                continue
            if any(part["limit"] != row["limit"] for part in parts):
                return f"{name}: a part of {row} has another limit"
            # Kind 3, Ranges: the range is cut at these ports, and nowhere else.
            pieces = [(a + 1, b - 1) for a, b in pairwise([row["from"] - 1, *cuts, row["to"] + 1]) if b - a > 1]
            if _no_gaps_inside(data):
                if [(part["from"], part["to"]) for part in parts] != pieces:
                    return f"{name}: {row} is not cut at the ports only"
                continue
            for first, last in pieces:
                within = [part for part in parts if first <= part["from"] and part["to"] <= last]
                if len(within) > 1:
                    return f"{name}: {row} is cut elsewhere too"
                if first == row["from"] and [part["from"] for part in within] != [first]:
                    return f"{name}: {row} begins elsewhere"
                if last == row["to"] and [part["to"] for part in within] != [last]:
                    return f"{name}: {row} ends elsewhere"
        if rest:
            return f"{name}: {rest[0]} is new"
    return None


def _swapped(data):
    """Neighbouring rules without a common port change places, and a last rule opens a port that is open already.
    Also the first number of each pair, and (number of the rule that opened the port, port) or None."""
    rules, pairs = _explicit(data["rules"]), []
    late = _late_port(rules) if len(rules) < MOST_RULES else None
    number = 1
    while number < len(rules):
        a, b = rules[number - 1], rules[number]
        apart = {a["protocol"], b["protocol"]} == {"tcp", "udp"} or not _overlap(a, b["from"], b["to"])
        if apart and a["enabled"] and b["enabled"] and a["action"] == b["action"] == "open":
            pairs.append(number)
            number += 1
        number += 1
    changed = list(rules)
    for number in pairs:
        changed[number - 1], changed[number] = rules[number], rules[number - 1]
    if late:
        changed.append({**_new(rules[late[0] - 1], "open"), "from": late[1], "to": late[1]})
    return {**data, "rules": changed}, pairs, late


def _late_port(rules):
    """The first or last port of an open rule that no later rule and no final rule is for."""
    for number, rule in enumerate(rules, 1):
        if not rule["enabled"] or rule["action"] != "open":
            continue
        others = [other for i, other in enumerate(rules, 1) if other["enabled"] and (i > number or other["final"])]
        for port in (rule["to"], rule["from"]):
            if not any(_overlap(other, port, port) for other in others):
                return number, port
    return None


def _compare_swapped(data, output, changed, changed_output):
    # Kind 3, Which rule decides: the order only matters for rules that apply to the same port.
    # Kind 3, Limits: an open rule without a limit doesn't change the limit of a port that is open already.
    _, pairs, late = _swapped(data)
    for name in NAMES:
        old, new = output[name], changed_output[name]
        if new["open"] != old["open"]:
            return f"{name}: open went from {old['open']} to {new['open']}"
        if [{**row, "rule": 0} for row in old["ranges"]] != [{**row, "rule": 0} for row in new["ranges"]]:
            return f"{name}: the ranges are not the same ones"
        for row, after in zip(old["ranges"], new["ranges"]):
            before = row["rule"]
            if late and row["from"] <= late[1] <= row["to"] and not _stays(data, row, late[0]):
                continue
            # Kind 3, Ranges: of rules with equally many ports the highest number counts. So the first of a pair is given
            # only if it has more ports than the second, and it is still given in its new place.
            allowed = {before + 1} if before in pairs else {before - 1, before} if before - 1 in pairs else {before}
            if after["rule"] not in allowed:
                return f"{name}: {row} now has rule {after['rule']}"
    return None


def _stays(data, row, opener):
    """Whether one port of `opener` that goes to a new rule surely leaves the range its rule."""
    # Kind 1, Ranges: the rule with the most ports has at least an equal part of them, here two or more.
    size = row["to"] - row["from"] + 1
    deciders = sum(rule["enabled"] and rule["action"] == "open" and _overlap(rule, row["from"], row["to"]) > 0
                   for rule in data["rules"]) + (data["default"] == "open")
    if not _no_gaps_inside(data):
        return False
    return size >= 3 if deciders == 1 else row["rule"] != opener and size > deciders
