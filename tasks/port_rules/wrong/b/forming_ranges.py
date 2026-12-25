"""Wrong: neighbouring open ports with the same limit are split into two ranges where the deciding rule changes."""

from collections import Counter

LAST_PORT = 65535


def resolve_protocols(rules):
    protocols = []
    for rule in rules:
        if rule["protocol"] is not None:
            protocols.append(rule["protocol"])
        else:
            protocols.append(protocols[-1] if protocols else "any")
    return protocols


def read_rules(rules, port, default):
    """(open or not, limit, number of the deciding rule) for one port."""
    decision, decided_by, limit = default, 0, None
    for number, first, last, rule in rules:
        if not first <= port <= last:
            continue
        if rule["action"] == "reset":
            decision, decided_by, limit = default, 0, None
        else:
            decision, decided_by = rule["action"], number
            if rule["limit"] is not None:
                limit = rule["limit"] if limit is None else min(limit, rule["limit"])
        if rule["final"]:
            break
    return decision == "open", limit, decided_by


def report(rules, default, max_gap):
    starts = {1}
    for _, first, last, _ in rules:
        starts.update((first, last + 1))
    starts.discard(LAST_PORT + 1)
    starts = sorted(starts)

    total = 0
    ranges = []  # [first, last, limit, ports per rule]
    latest = None  # the rule that decides the last open block
    blocked = False  # whether a rule closes a port after the last range
    for first, following in zip(starts, starts[1:] + [LAST_PORT + 1]):
        is_open, limit, number = read_rules(rules, first, default)
        if not is_open:
            blocked = blocked or number > 0
            continue
        size = following - first
        total += size
        joins = False
        if ranges and ranges[-1][2] == limit:
            gap = first - ranges[-1][1] - 1
            joins = number == latest if gap == 0 else not blocked and gap <= max_gap
        if joins:
            ranges[-1][1] = following - 1
        else:
            ranges.append([first, following - 1, limit, Counter()])
        ranges[-1][3][number] += size
        latest = number
        blocked = False

    return {
        "open": total,
        "ranges": [
            {"from": first, "to": last, "limit": limit, "rule": max(ports, key=lambda n: (ports[n], n))}
            for first, last, limit, ports in ranges
        ],
    }


def solve(data):
    protocols = resolve_protocols(data["rules"])
    result = {}
    for name in ("tcp", "udp"):
        rules = []
        for number, (rule, protocol) in enumerate(zip(data["rules"], protocols), 1):
            if rule["enabled"] and protocol in (name, "any"):
                last = rule["from"] if rule["to"] is None else rule["to"]
                rules.append((number, rule["from"], last, rule))
        result[name] = report(rules, data["default"], data["max_gap"])
    return result
