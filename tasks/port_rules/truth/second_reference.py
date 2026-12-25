"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

It works backwards and with sets of ports held as sorted blocks: each rule, from the last to the first, is asked which
ports it decides, by taking away the ports that a final rule before it or a reset or decision after it has claimed.
"""
import json

ALL = [(1, 65535)]


def _both(a, b):
    """The ports in both sets."""
    return sorted((max(x[0], y[0]), min(x[1], y[1])) for x in a for y in b if max(x[0], y[0]) <= min(x[1], y[1]))


def _minus(a, b):
    for low, high in b:
        a = [part for x, y in a for part in ((x, min(y, low - 1)), (max(x, high + 1), y)) if part[0] <= part[1]]
    return a


def _size(ports):
    return sum(high - low + 1 for low, high in ports)


def _protocol(rules, place):
    while place >= 0 and rules[place]["protocol"] is None:
        place -= 1
    return "any" if place < 0 else rules[place]["protocol"]


def _result(data, name):
    rules = data["rules"]
    reads = {}  # {rule number: the ports for which it is read}
    unread = ALL
    for place, rule in enumerate(rules):
        if rule["enabled"] and _protocol(rules, place) in ("any", name):
            reads[place + 1] = _both(unread, [(rule["from"], rule["from"] if rule["to"] is None else rule["to"])])
            if rule["final"]:
                unread = _minus(unread, reads[place + 1])

    decided = {}  # {rule number, 0 for the default: its ports}
    undecided, standing = ALL, ALL  # ports without a later decision or reset, and ports without a later reset
    limited = []  # (limit, ports)
    for number in sorted(reads, reverse=True):
        rule = rules[number - 1]
        if rule["action"] == "reset":
            standing = _minus(standing, reads[number])
            continue
        mine = _both(reads[number], standing)
        decided[number] = _both(mine, undecided)
        undecided = _minus(undecided, mine)
        if rule["limit"] is not None:
            limited.append((rule["limit"], mine))
    decided[0] = undecided

    def is_open(number):
        return (rules[number - 1]["action"] if number else data["default"]) == "open"

    pieces = []  # (first, last, limit, decider) of open ports
    for number, ports in decided.items():
        if is_open(number):
            for limit, held in sorted(limited, key=lambda pair: pair[0]):
                pieces += [(*part, limit, number) for part in _both(ports, held)]
                ports = _minus(ports, held)
            pieces += [(*part, None, number) for part in ports]
    pieces.sort()

    shut = [part for number, ports in decided.items() if number and not is_open(number) for part in ports]
    groups = []
    for piece in pieces:
        if groups:
            before = groups[-1][-1]
            between = [(before[1] + 1, piece[0] - 1)]
            if before[2] == piece[2] and _size(between) <= data["max_gap"] and not _both(between, shut):
                groups[-1].append(piece)
                continue
        groups.append([piece])

    def busiest(group):
        return max((_size([(low, high) for low, high, _, other in group if other == number]), number)
                   for *_, number in group)[1]

    return {
        "open": _size([piece[:2] for piece in pieces]),
        "ranges": [{"from": group[0][0], "to": group[-1][1], "limit": group[0][2], "rule": busiest(group)}
                   for group in groups],
    }


def reference(data):
    return {"tcp": _result(data, "tcp"), "udp": _result(data, "udp")}


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
