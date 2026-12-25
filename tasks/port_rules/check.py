"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from collections import Counter

LAST_PORT = 65535


def _read_rules(rules):
    """(number, protocol, first port, last port, rule) of the rules that are switched on."""
    protocol = "any"
    active = []
    for number, rule in enumerate(rules, 1):
        if rule["protocol"] is not None:
            protocol = rule["protocol"]
        last = rule["from"] if rule["to"] is None else rule["to"]
        if rule["enabled"]:
            active.append((number, protocol, rule["from"], last, rule))
    return active


def _decide(rules):
    """(number of the deciding rule or 0, its action or None, limit) from the rules that apply to a port."""
    decider, action, limits = 0, None, []
    for number, rule in rules:
        if rule["action"] == "reset":
            decider, action, limits = 0, None, []
        else:
            decider, action = number, rule["action"]
            if rule["limit"] is not None:
                limits.append(rule["limit"])
        if rule["final"]:
            break
    return decider, action, min(limits, default=None)


def _one_protocol(rules, default, max_gap):
    cuts = sorted({1, LAST_PORT + 1} | {first for _, first, _, _ in rules} | {last + 1 for _, _, last, _ in rules})
    ranges = []
    gap = 0  # closed ports since the last open one, or None if a rule closed one of them
    total = 0
    for start, after in zip(cuts, cuts[1:]):
        size = after - start
        decider, action, limit = _decide([(n, rule) for n, first, last, rule in rules if first <= start <= last])
        if (action or default) == "close":
            gap = None if gap is None or action == "close" else gap + size
            continue
        total += size
        joined = ranges and ranges[-1]["limit"] == limit and gap is not None and gap <= max_gap
        if not joined:
            ranges.append({"from": start, "to": None, "limit": limit, "rule": Counter()})
        ranges[-1]["to"] = after - 1
        ranges[-1]["rule"][decider] += size
        gap = 0
    for row in ranges:
        row["rule"] = max(row["rule"], key=lambda number: (row["rule"][number], number))
    return {"open": total, "ranges": ranges}


def reference(data):
    active = _read_rules(data["rules"])
    return {
        name: _one_protocol(
            [(number, first, last, rule) for number, protocol, first, last, rule in active
             if protocol in (name, "any")],
            data["default"], data["max_gap"])
        for name in ("tcp", "udp")
    }


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    return _difference(output, reference(data), "output")


def _difference(got, want, where):
    """The first place where two JSON values differ, or None. 1, 1.0 and true all differ."""
    if type(got) is not type(want):
        return f"{where}: {type(want).__name__} expected"
    if type(want) is dict:
        if got.keys() != want.keys():
            return f"{where}: not the keys {', '.join(want)}"
        pairs = [(got[key], want[key], f"{where}.{key}") for key in want]
    elif type(want) is list:
        if len(got) != len(want):
            return f"{where}: {len(want)} entries expected"
        pairs = [(a, b, f"{where}[{i}]") for i, (a, b) in enumerate(zip(got, want))]
    else:
        return None if got == want else f"{where}: not {want}"
    return next((reason for pair in pairs if (reason := _difference(*pair))), None)
