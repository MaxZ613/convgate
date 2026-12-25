def solve(data):
    points = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]
    n = len(points)

    def pt(place):
        return points[place - 1] if 1 <= place <= n else 0

    players = {}
    for ev in data["events"]:
        day = ev["day"]
        groups = {}
        for r in ev["results"]:
            p = r["place"]
            if p is None:
                players.setdefault(r["player"], []).append((day, 0, True, False))
            else:
                groups.setdefault(p, []).append(r["player"])
        for p, names in groups.items():
            k = len(names)
            total = sum(pt(p + i) for i in range(k))
            v = total // k
            if day <= half:
                v = (v + 1) // 2
            for nm in names:
                players.setdefault(nm, []).append((day, v, False, p == 1))

    rows = []
    for nm, res in players.items():
        dqs = [r for r in res if r[2]]
        others = [r for r in res if not r[2]]
        slots = max(0, best - len(dqs))
        # sort by points desc, day desc
        others.sort(key=lambda r: (r[1], r[0]), reverse=True)
        counted = others[:slots]
        dropped = others[slots:]
        pts = sum(r[1] for r in counted)
        firsts = sum(1 for r in counted if r[3])
        total = sum(r[1] for r in res)
        rows.append({
            "player": nm,
            "points": pts,
            "firsts": firsts,
            "total": total,
            "starts": len(res),
            "dropped": sorted(r[0] for r in dropped),
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total"], r["player"]))
    unranked.sort(key=lambda r: r["player"])

    out = []
    prev_key = None
    prev_rank = None
    for i, r in enumerate(ranked):
        key = (r["points"], r["firsts"], r["total"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key, prev_rank = key, rank
        out.append({"rank": rank, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    for r in unranked:
        out.append({"rank": None, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out
