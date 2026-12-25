"""Writes versions as text of fixed width, so that text order is version order, and drops releases rule by rule."""

from datetime import date

LETTER = {"preview": "a", "beta": "b", "rc": "c", "": "d", "fix": "e"}


def normal(version):
    """For example 2.10-rc3 becomes 002010000000c03."""
    number, _, stage = version.partition("-")
    text = "".join(part.zfill(3) for part in number.split(".")).ljust(12, "0")
    word = stage.strip("123456789" + "0")
    counter = stage.removeprefix(word) or "1"
    return text + LETTER[word] + counter.zfill(2)


def unfinished(text):
    return text[12] in "abc"


def solve(data):
    today = date.fromisoformat(data["today"]).toordinal()
    limits = {"from": [], "below": [], "upto": [], "not": []}
    for limit in data["limits"]:
        limits[limit["kind"]].append(limit["version"])
    current = "" if data["current"] is None else normal(data["current"])

    left = [(normal(release["version"]), release) for release in data["releases"]]

    if limits["from"]:
        lowest = max(map(normal, limits["from"]))
        left = [(v, r) for v, r in left if v >= lowest]
    if limits["below"]:
        # A limit without a stage also shuts out the unfinished versions of its number, so it starts at the number alone.
        ends = [normal(version) for version in limits["below"]]
        end = min(e[:12] if e[12] == "d" else e for e in ends)
        left = [(v, r) for v, r in left if v < end]
    for version in limits["upto"]:
        width = 3 * (version.count(".") + 1)
        left = [(v, r) for v, r in left if v[:width] <= normal(version)[:width]]
    shut_out = set(map(normal, limits["not"]))
    left = [(v, r) for v, r in left if v not in shut_out]

    asked_for = {normal(version)[:12] for version in limits["from"] if unfinished(normal(version))}
    left = [(v, r) for v, r in left if not unfinished(v) or v[:12] in asked_for]
    left = [(v, r) for v, r in left if not r["withdrawn"] or v == current]
    left = [
        (v, r)
        for v, r in left
        if v[12] == "e" or date.fromisoformat(r["released"]).toordinal() + data["wait"] < today
    ]

    left.sort(key=lambda pair: (pair[0], -pair[1]["build"]), reverse=True)
    offered = [{"version": r["version"], "build": r["build"]} for _, r in left]

    pick = None
    candidates = [(v, r["build"], r["version"]) for v, r in left if v >= current]
    if candidates:
        choose_line = min if current else max
        line = choose_line(v[:3] for v, _, _ in candidates)
        _, build, version = max(c for c in candidates if c[0].startswith(line))
        pick = {"version": version, "build": build}
    return {"offered": offered, "pick": pick}
