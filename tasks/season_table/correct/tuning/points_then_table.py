"""Hand out the points event by event, then build one record per player and rank them in one pass."""
from collections import defaultdict
from itertools import groupby


def event_points(event, scale, early):
    """{player: points}, with None for a disqualified player."""
    finishers = sorted((r for r in event["results"] if r["place"] is not None), key=lambda r: r["place"])
    awarded = {r["player"]: None for r in event["results"]}
    position = 0
    for _, group in groupby(finishers, key=lambda r: r["place"]):
        group = list(group)
        pot = sum(scale[p] if p < len(scale) else 0 for p in range(position, position + len(group)))
        each = pot // len(group)
        for r in group:
            awarded[r["player"]] = each - each // 2 if early else each
        position += len(group)
    return awarded


def solve(data):
    history = defaultdict(list)
    for event in sorted(data["events"], key=lambda e: e["day"], reverse=True):  # latest first
        awarded = event_points(event, data["points"], event["day"] <= data["half_until"])
        for r in event["results"]:
            history[r["player"]].append((event["day"], awarded[r["player"]], r["place"] == 1))

    ranked, rest = [], []
    for player in sorted(history):
        results = history[player]
        finished = [r for r in results if r[1] is not None]
        room = max(data["best"] - (len(results) - len(finished)), 0)
        finished.sort(key=lambda r: -r[1])  # stable, so later days stay ahead
        counting, dropped = finished[:room], finished[room:]
        total = sum(r[1] for r in counting)
        row = {"rank": None, "player": player, "points": total, "starts": len(results),
               "dropped": sorted(r[0] for r in dropped)}
        if len(results) >= data["min_starts"]:
            ranked.append(((total, sum(r[2] for r in counting), sum(r[1] for r in finished)), row))
        else:
            rest.append(row)

    ranked.sort(key=lambda pair: pair[0], reverse=True)  # stable too: names stay in order
    previous = None
    for i, (strength, row) in enumerate(ranked):
        row["rank"] = ranked[i - 1][1]["rank"] if strength == previous else i + 1
        previous = strength
    return [row for _, row in ranked] + rest
