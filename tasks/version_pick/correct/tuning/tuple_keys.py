"""Turns every version into a tuple that sorts the right way and checks each release against all rules in one loop."""

import re
from datetime import date

VERSION = re.compile(r"([\d.]+)(?:-([a-z]+)(\d*))?")
RANK = {"preview": 0, "beta": 1, "rc": 2, None: 3, "fix": 4}


def parse(text):
    """((four parts, rank of the stage, counter), number of parts written)."""
    number, stage, counter = VERSION.fullmatch(text).groups()
    parts = [int(part) for part in number.split(".")]
    padded = tuple(parts + [0] * (4 - len(parts)))
    return (padded, RANK[stage], int(counter or 1)), len(parts)


def meets(key, kind, limit, written):
    number, rank, _ = key
    if kind == "from":
        return key >= limit
    if kind == "not":
        return key != limit
    if kind == "upto":
        return number[:written] <= limit[0][:written]
    if limit[1] == 3 and rank < 3 and number == limit[0]:
        return False
    return key < limit


def solve(data):
    limits = [(limit["kind"], *parse(limit["version"])) for limit in data["limits"]]
    opened = {limit[0] for kind, limit, _ in limits if kind == "from" and limit[1] < 3}
    current = parse(data["current"])[0] if data["current"] is not None else None
    today = date.fromisoformat(data["today"])

    offered = []
    for release in data["releases"]:
        key, _ = parse(release["version"])
        if not all(meets(key, *limit) for limit in limits):
            continue
        if key[1] < 3 and key[0] not in opened:
            continue
        if release["withdrawn"] and key != current:
            continue
        age = (today - date.fromisoformat(release["released"])).days
        if key[1] != 4 and age <= data["wait"]:
            continue
        offered.append((key, release["build"], release["version"]))

    offered.sort(key=lambda entry: entry[1])
    offered.sort(key=lambda entry: entry[0], reverse=True)

    pick = None
    taking_part = [entry for entry in offered if current is None or entry[0] >= current]
    if taking_part:
        lines = [entry[0][0][0] for entry in taking_part]
        line = max(lines) if current is None else min(lines)
        _, build, version = max(entry for entry in taking_part if entry[0][0][0] == line)
        pick = {"version": version, "build": build}
    return {"offered": [{"version": v, "build": b} for _, b, v in offered], "pick": pick}
