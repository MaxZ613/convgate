"""Reads the rules for all ports at once and splits a stretch only where a rule covers part of it, by recursion."""

from collections import defaultdict
from typing import NamedTuple

NO_LIMIT = float("inf")


class Rule(NamedTuple):
    number: int
    first: int
    last: int
    action: str
    limit: float
    final: bool


class Stretch(NamedTuple):
    first: int
    last: int
    action: str
    limit: float
    number: int


def rules_for(name, raw_rules):
    chosen = []
    for index, raw in enumerate(raw_rules):
        source = index
        while source >= 0 and raw_rules[source]["protocol"] is None:
            source -= 1
        protocol = raw_rules[source]["protocol"] if source >= 0 else "any"
        if raw["enabled"] and protocol in ("any", name):
            last = raw["to"] if raw["to"] is not None else raw["from"]
            limit = raw["limit"] if raw["limit"] is not None else NO_LIMIT
            chosen.append(Rule(index + 1, raw["from"], last, raw["action"], limit, raw["final"]))
    return chosen


def read(rules, position, stretch, untouched):
    """The stretches that `stretch` falls into once the rules from `position` on are read, lowest port first."""
    first, last = stretch.first, stretch.last
    while position < len(rules):
        rule = rules[position]
        if rule.last < first or rule.first > last:
            position += 1
            continue
        if rule.first > first:
            yield from read(rules, position, stretch._replace(last=rule.first - 1), untouched)
            yield from read(rules, position, stretch._replace(first=rule.first), untouched)
            return
        if rule.last < last:
            yield from read(rules, position, stretch._replace(last=rule.last), untouched)
            yield from read(rules, position + 1, stretch._replace(first=rule.last + 1), untouched)
            return
        if rule.action == "reset":
            stretch = Stretch(first, last, *untouched)
        else:
            stretch = Stretch(first, last, rule.action, min(stretch.limit, rule.limit), rule.number)
        if rule.final:
            break
        position += 1
    yield stretch


def join(left, right, closed, max_gap):
    """Whether two ranges that follow each other are listed as one."""
    if left[0].limit != right[0].limit:
        return False
    between = [s for s in closed if left[-1].last < s.first < right[0].first]
    if any(s.number for s in between):
        return False
    return not between or right[0].first - left[-1].last - 1 <= max_gap


def main_rule(stretches):
    ports = defaultdict(int)
    for s in stretches:
        ports[s.number] += s.last - s.first + 1
    most = max(ports.values())
    return max(number for number, size in ports.items() if size == most)


def solve(data):
    untouched = (data["default"], NO_LIMIT, 0)
    result = {}
    for name in ("tcp", "udp"):
        rules = rules_for(name, data["rules"])
        stretches = list(read(rules, 0, Stretch(1, 65535, *untouched), untouched))
        opened = [s for s in stretches if s.action == "open"]
        closed = [s for s in stretches if s.action == "close"]

        ranges = []
        for s in opened:
            if ranges and join(ranges[-1], [s], closed, data["max_gap"]):
                ranges[-1].append(s)
            else:
                ranges.append([s])
        result[name] = {
            "open": sum(s.last - s.first + 1 for s in opened),
            "ranges": [
                {
                    "from": group[0].first,
                    "to": group[-1].last,
                    "limit": None if group[0].limit == NO_LIMIT else group[0].limit,
                    "rule": main_rule(group),
                }
                for group in ranges
            ],
        }
    return result
