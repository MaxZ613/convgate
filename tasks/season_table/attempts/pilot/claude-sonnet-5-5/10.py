def solve(data):
    from collections import defaultdict
    points = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pt(place):
        return points[place - 1] if 1 <= place <= len(points) else 0

    players = defaultdict(list)  # name -> list of (day, pts, dq, first)
    for ev in data["events"]:
        day = ev["day"]
        groups = defaultdict(list)
        for r in ev["results"]:
            if r["place"] is None:
                players[r["player"]].append((day, 0, True, False))
            else:
                groups[r["place"]].append(r["player"])
        for place, names in groups.items():
            k = len(names)
            total = sum(pt(place + i) for i in range(k))
            p = total // k
            if day <= half:
                p = (p + 1) // 2
            for n in names:
                players[n].append((day, p, False, place == 1))

    rows = []
    for name, res in players.items():
        dqs = [r for r in res if r[2]]
        others = [r for r in res if not r[2]]
        slots = max(0, best - len(dqs))
        others.sort(key=lambda r: (r[1], r[0]), reverse=True)
        counted = others[:slots]
        dropped = others[slots:]
        pts = sum(r[1] for r in counted)
        firsts = sum(1 for r in counted if r[3])
        total = sum(r[1] for r in res)
        rows.append({
            "player": name,
            "points": pts,
            "starts": len(res),
            "dropped": sorted(r[0] for r in dropped),
            "firsts": firsts,
            "total": total,
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total"], r["player"]))
    out = []
    prev = None
    rank = 0
    for i, r in enumerate(ranked):
        key = (r["points"], r["firsts"], r["total"])
        if key != prev:
            rank = i + 1
            prev = key
        out.append({"rank": rank, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    unranked.sort(key=lambda r: r["player"])
    for r in unranked:
        out.append({"rank": None, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out
