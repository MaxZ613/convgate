"""Wrong: places beyond the end of `points` earn the last points in the list instead of 0."""


def event_points(results, points):
    """Points per place for one event, ties shared."""
    tied = {}
    for result in results:
        if result["place"] is not None:
            tied[result["place"]] = tied.get(result["place"], 0) + 1
    shares = {}
    for place, count in tied.items():
        taken = [points[min(p, len(points)) - 1] for p in range(place, place + count)]
        shares[place] = sum(taken) // count
    return shares


def solve(data):
    players = {}
    for event in data["events"]:
        shares = event_points(event["results"], data["points"])
        for result in event["results"]:
            place = result["place"]
            earned = 0 if place is None else shares[place]
            if event["day"] <= data["half_until"]:
                earned = (earned + 1) // 2
            players.setdefault(result["player"], []).append((earned, event["day"], place))

    ranked, unranked = [], []
    for name, results in players.items():
        out = [r for r in results if r[2] is None]
        rest = sorted((r for r in results if r[2] is not None), key=lambda r: (r[0], r[1]), reverse=True)
        room = max(0, data["best"] - len(out))
        counted, dropped = rest[:room], rest[room:]
        entry = {"rank": None, "player": name, "points": sum(r[0] for r in counted), "starts": len(results),
                 "dropped": sorted(r[1] for r in dropped)}
        if len(results) < data["min_starts"]:
            unranked.append(entry)
        else:
            wins = sum(1 for r in counted if r[2] == 1)
            ranked.append(((-entry["points"], -wins, -sum(r[0] for r in results)), entry))

    ranked.sort(key=lambda pair: (pair[0], pair[1]["player"]))
    previous = None
    for index, (key, entry) in enumerate(ranked):
        entry["rank"] = previous[1] if previous and previous[0] == key else index + 1
        previous = key, entry["rank"]
    return [entry for _, entry in ranked] + sorted(unranked, key=lambda entry: entry["player"])
