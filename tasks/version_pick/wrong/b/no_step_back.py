"""Wrong: releases of the installed line take part even if they are lower than `current`."""
from datetime import date

RANK = {"preview": 0, "beta": 1, "rc": 2, "fix": 4}
TAIL = 1000  # room for stage and counter: stage * 100 + counter


def encode(text):
    """(number * TAIL + stage and counter, number, is it unfinished?, is it a fix?)"""
    number, dash, stage = text.partition("-")
    parts = number.split(".")
    value = 0
    for i in range(4):
        value = value * 1000 + (int(parts[i]) if i < len(parts) else 0)
    if not dash:
        return value * TAIL + 300, value, False, False
    name = "".join(c for c in stage if c.isalpha())
    counter = int(stage[len(name):] or "1")
    return value * TAIL + RANK[name] * 100 + counter, value, name != "fix", name == "fix"


def solve(data):
    low, high, banned, cut = 0, None, set(), []
    opened, closed = set(), set()
    for limit in data["limits"]:
        full, number, unfinished, _ = encode(limit["version"])
        if limit["kind"] == "from":
            low = max(low, full)
            if unfinished:
                opened.add(number)
        elif limit["kind"] == "below":
            high = full if high is None else min(high, full)
            if "-" not in limit["version"]:
                closed.add(number)
        elif limit["kind"] == "upto":
            unit = 1000 ** (3 - limit["version"].count("."))
            cut.append((unit, number // unit))
        else:
            banned.add(full)

    now = None if data["current"] is None else encode(data["current"])[0]
    today = date.fromisoformat(data["today"]).toordinal()
    offer = []
    for release in data["releases"]:
        full, number, unfinished, fix = encode(release["version"])
        if full < low or (high is not None and full >= high) or full in banned:
            continue
        if any(number // unit > bound for unit, bound in cut):
            continue
        if unfinished and (number in closed or number not in opened):
            continue
        if release["withdrawn"] and full != now:
            continue
        if not fix and today - date.fromisoformat(release["released"]).toordinal() <= data["wait"]:
            continue
        offer.append((full, release["build"], release["version"]))

    offer.sort(key=lambda row: (-row[0], row[1]))
    line = 1000**3 * TAIL
    pool = [row for row in offer if now is None or row[0] // line >= now // line]
    if now is not None and pool:
        lowest = min(row[0] // line for row in pool)
        pool = [row for row in pool if row[0] // line == lowest]
    best = max(pool, default=None)
    return {
        "offered": [{"version": version, "build": build} for _, build, version in offer],
        "pick": {"version": best[2], "build": best[1]} if best else None,
    }
