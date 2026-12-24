"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Nothing is sorted by points: what is dropped and who is ahead of whom is counted pair by pair.
"""
import json
from datetime import date
from fractions import Fraction
from math import ceil, floor


def _worth(data, event, place):
    if place is None:
        return 0
    together = sum(result["place"] == place for result in event["results"])
    listed = dict(enumerate(data["points"], start=1))
    worth = floor(Fraction(sum(listed.get(p, 0) for p in range(place, place + together)), together))
    early = date.fromisoformat(event["day"]) <= date.fromisoformat(data["half_until"])
    return ceil(Fraction(worth, 2)) if early else worth


def _before(a, b):
    """Does result `a` get a counting place before result `b`? A result is (disqualified, points, day, place)."""
    if a[0] or b[0]:
        return a[0]
    return a[1] > b[1] or (a[1] == b[1] and a[2] > b[2])


def _ahead(a, b):
    """Is player `a` ahead of player `b`? Compares season points, then first places, then all points."""
    for x, y in zip(a, b):
        if x != y:
            return x > y
    return False


def reference(data):
    names = {result["player"] for event in data["events"] for result in event["results"]}
    rows, strength = {}, {}
    for name in names:
        results = [
            (result["place"] is None, _worth(data, event, result["place"]), date.fromisoformat(event["day"]), result["place"])
            for event in data["events"] for result in event["results"] if result["player"] == name
        ]
        dropped = [
            r for r in results if not r[0] and sum(_before(other, r) for other in results if other is not r) >= data["best"]
        ]
        points = sum(r[1] for r in results) - sum(r[1] for r in dropped)
        wins = sum(r[3] == 1 for r in results) - sum(r[3] == 1 for r in dropped)
        if len(results) >= data["min_starts"]:
            strength[name] = (points, wins, sum(r[1] for r in results))
        rows[name] = {"player": name, "points": points, "starts": len(results),
                      "dropped": [day.isoformat() for day in sorted(r[2] for r in dropped)]}
    table = []
    for name, row in rows.items():
        rank = 1 + sum(_ahead(other, strength[name]) for other in strength.values()) if name in strength else None
        table.append(({"rank": rank} | row))
    return sorted(table, key=lambda row: (row["rank"] is None, row["rank"] or 0, row["player"]))


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
