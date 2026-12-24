"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from collections import Counter


def reference(data):
    players = {}  # {player: [(points, day, place), ...]}
    for event in data["events"]:
        tied = Counter(result["place"] for result in event["results"])
        for result in event["results"]:
            place, points = result["place"], 0
            if place is not None:
                points = sum(data["points"][place - 1 : place - 1 + tied[place]]) // tied[place]
            if event["day"] <= data["half_until"]:
                points = (points + 1) // 2
            players.setdefault(result["player"], []).append((points, event["day"], place))

    ranked, unranked = [], []
    for player, results in players.items():
        disqualified = [result for result in results if result[2] is None]
        others = sorted((result for result in results if result[2] is not None), key=lambda r: r[:2], reverse=True)
        room = max(0, data["best"] - len(disqualified))
        counting = others[:room]
        row = {
            "rank": None,
            "player": player,
            "points": sum(points for points, _, _ in counting),
            "starts": len(results),
            "dropped": sorted(day for _, day, _ in others[room:]),
        }
        if len(results) < data["min_starts"]:
            unranked.append(row)
        else:
            firsts = sum(place == 1 for _, _, place in counting)
            key = (-row["points"], -firsts, -sum(points for points, _, _ in results))
            ranked.append((key, player, row))

    ranked.sort(key=lambda entry: entry[:2])
    keys = [key for key, _, _ in ranked]
    for key, _, row in ranked:
        row["rank"] = keys.index(key) + 1
    return [row for _, _, row in ranked] + sorted(unranked, key=lambda row: row["player"])


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} players"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"entry {i}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"entry {i}: {key} is not {want[key]!r}"
    return None
