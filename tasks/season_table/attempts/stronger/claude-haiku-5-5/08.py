from datetime import date


def solve(data):
    events = data.get("events", []) or []
    points = data.get("points", []) or []
    best = data["best"]
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data["min_starts"]

    # Per-player list of entries: dict with day, pts (after half), disq flag, place
    players = {}

    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", []) or []
        # group non-disqualified results by place
        by_place = {}
        for r in results:
            if r["place"] is not None:
                by_place.setdefault(r["place"], []).append(r["player"])
        # compute per player points for this event
        for r in results:
            name = r["player"]
            entry = players.setdefault(name, [])
            if r["place"] is None:
                pts = 0
                disq = True
            else:
                disq = False
                place = r["place"]
                tied = by_place[place]
                k = len(tied)
                total = 0
                for p in range(place, place + k):
                    if 1 <= p <= len(points):
                        total += points[p - 1]
                pts = total // k
            if day <= half_until and not disq:
                pts = (pts + 1) // 2
            entry.append({"day": day, "pts": pts, "disq": disq,
                          "first": (not disq and r["place"] == 1)})

    # Note: half-season halving applies to points; disqualified points are 0 anyway.
    table = []
    for name, entries in players.items():
        starts = len(entries)
        disqs = [e for e in entries if e["disq"]]
        non = [e for e in entries if not e["disq"]]
        # sort non-disq by points desc, later day first
        non_sorted = sorted(non, key=lambda e: (-e["pts"], -e["day"].toordinal()))
        remaining = best - len(disqs)
        if remaining < 0:
            remaining = 0
        counted_non = non_sorted[:remaining]
        dropped_non = non_sorted[remaining:]
        counted = disqs + counted_non
        dropped = sorted(dropped_non, key=lambda e: e["day"])
        season_points = sum(e["pts"] for e in counted)
        firsts = sum(1 for e in counted if e["first"])
        total_all = sum(e["pts"] for e in entries)
        table.append({
            "player": name,
            "points": season_points,
            "starts": starts,
            "firsts": firsts,
            "total_all": total_all,
            "dropped": [e["day"].isoformat() for e in dropped],
            "ranked": starts >= min_starts,
        })

    ranked = [t for t in table if t["ranked"]]
    unranked = [t for t in table if not t["ranked"]]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"], t["player"]))
    out = []
    prev_key = None
    prev_rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total_all"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key = key
        prev_rank = rank
        out.append({"rank": rank, "player": t["player"], "points": t["points"],
                    "starts": t["starts"], "dropped": t["dropped"]})

    unranked.sort(key=lambda t: t["player"])
    for t in unranked:
        out.append({"rank": None, "player": t["player"], "points": t["points"],
                    "starts": t["starts"], "dropped": t["dropped"]})

    return out
