def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    players = {}  # name -> list of (day, points, is_dq, is_first)
    for ev in events:
        day = ev["day"]
        res = ev["results"]
        groups = {}
        for r in res:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r["player"])
        for p, names in groups.items():
            k = len(names)
            total = 0
            for i in range(k):
                idx = p - 1 + i
                if 0 <= idx < len(pts):
                    total += pts[idx]
            each = total // k
            if day <= half_until:
                each = (each + 1) // 2
            for n in names:
                players.setdefault(n, []).append((day, each, False, p == 1))
        for r in res:
            if r["place"] is None:
                players.setdefault(r["player"], []).append((day, 0, True, False))

    info = []
    for name, rs in players.items():
        dqs = [r for r in rs if r[2]]
        others = [r for r in rs if not r[2]]
        remaining = max(0, best - len(dqs))
        # points desc, later day first
        others.sort(key=lambda r: (r[1], r[0]), reverse=True)
        counted = others[:remaining]
        dropped = others[remaining:]
        season = sum(r[1] for r in counted)
        firsts = sum(1 for r in counted if r[3])
        total = sum(r[1] for r in rs)
        info.append({
            "player": name,
            "points": season,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
            "key": (-season, -firsts, -total),
        })

    ranked = [x for x in info if x["starts"] >= min_starts]
    unranked = [x for x in info if x["starts"] < min_starts]
    keys = [x["key"] for x in ranked]
    for x in ranked:
        x["rank"] = 1 + sum(1 for k in keys if k < x["key"])
    ranked.sort(key=lambda x: (x["rank"], x["player"]))
    unranked.sort(key=lambda x: x["player"])
    for x in unranked:
        x["rank"] = None

    out = []
    for x in ranked + unranked:
        out.append({
            "rank": x["rank"],
            "player": x["player"],
            "points": x["points"],
            "starts": x["starts"],
            "dropped": x["dropped"],
        })
    return out
