"""Wrong: a close rule wipes the limits of the rules before it, so they are gone when a later rule opens the port."""
import bisect

END = 65536


class Line:
    """Segments [start, next start) with a state (decider, action, limit, finished)."""

    def __init__(self):
        self.starts = [1, END]
        self.states = [(0, None, None, False)]

    def cut(self, port):
        at = bisect.bisect_left(self.starts, port)
        if self.starts[at] != port:
            self.starts.insert(at, port)
            self.states.insert(at, self.states[at - 1])
        return at

    def apply(self, number, rule, first, last):
        begin = self.cut(first)
        stop = self.cut(last + 1)
        for i in range(begin, stop):
            decider, action, limit, finished = self.states[i]
            if finished:
                continue
            if rule["action"] == "reset":
                decider, action, limit = 0, None, None
            elif rule["action"] == "close":
                decider, action, limit = number, "close", None
            else:
                decider, action = number, "open"
                if rule["limit"] is not None:
                    limit = rule["limit"] if limit is None else min(limit, rule["limit"])
            self.states[i] = (decider, action, limit, rule["final"])


def _report(line, default, max_gap):
    blocks = []  # [first, last, kind, limit, {decider: open ports}], kind: open, shut by a rule, or bare
    for first, after, (decider, action, limit, _) in zip(line.starts, line.starts[1:], line.states):
        kind = "open" if (action or default) == "open" else "shut" if action else "bare"
        limit = limit if kind == "open" else None
        if not blocks or blocks[-1][2:4] != [kind, limit]:
            blocks.append([first, 0, kind, limit, {}])
        blocks[-1][1] = after - 1
        blocks[-1][4][decider] = blocks[-1][4].get(decider, 0) + after - first

    merged = []
    for i, (first, last, kind, limit, shares) in enumerate(blocks):
        if kind != "open":
            continue
        bridge = i >= 2 and blocks[i - 1][2] == "bare" and blocks[i - 2][2] == "open"
        if bridge and blocks[i - 2][3] == limit and first - blocks[i - 2][1] - 1 <= max_gap:
            merged[-1][1] = last
            for number, ports in shares.items():
                merged[-1][3][number] = merged[-1][3].get(number, 0) + ports
        else:
            merged.append([first, last, limit, dict(shares)])
    return {
        "open": sum(sum(shares.values()) for *_, shares in merged),
        "ranges": [
            {"from": first, "to": last, "limit": limit, "rule": max((ports, n) for n, ports in shares.items())[1]}
            for first, last, limit, shares in merged
        ],
    }


def solve(data):
    lines = {"tcp": Line(), "udp": Line()}
    previous = "any"
    for number, rule in enumerate(data["rules"], 1):
        previous = rule["protocol"] or previous
        if rule["enabled"]:
            last = rule["from"] if rule["to"] is None else rule["to"]
            for name in lines if previous == "any" else [previous]:
                lines[name].apply(number, rule, rule["from"], last)
    return {name: _report(line, data["default"], data["max_gap"]) for name, line in lines.items()}
