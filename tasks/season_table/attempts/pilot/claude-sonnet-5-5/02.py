def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pt(i):
        # points for place i (1-based)
        return pts[i - 1] if 1 <= i <= len(pts) else 0

    players = {}  # name -> list of (day, points, is_dq, place)
    for ev in events:
        day = ev["day"]
        res = ev.get("results", [])
        counts = {}
        for r in res:
            if r["place"] is not None:
                counts[r["place"]] = counts.get(r["place"], 0) + 1
        for r in res:
            name = r["player"]
            p = r["place"]
            if p is None:
                players.setdefault(name, []).append((day, 0, True, None))
                continue
            k = counts[p]
            total = sum(pt(p + j) for j in range(k))
            v = total // k
            if day <= half:
                v = (v + 1) // 2
            players.setdefault(name, []).append((day, v, False, p))

    rows = []
    for name, rs in players.items():
        dq = [r for r in rs if r[2]]
        others = [r for r in rs if not r[2]]
        slots = max(0, best - len(dq))
        # sort by points desc, later day first
        others_sorted = sorted(others, key=lambda r: (r[1], r[0]), reverse=True)
        kept = others_sorted[:slots]
        dropped = others_sorted[slots:]
        points = sum(r[1] for r in kept)
        firsts = sum(1 for r in kept if r[3] == 1)
        total = sum(r[1] for r in rs)
        rows.append({
            "player": name,
            "points": points,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
            "key": (-points, -firsts, -total),
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (r["key"], r["player"]))
    out = []
    prev_key = None
    rank = None
    for i, r in enumerate(ranked):
        if r["key"] != prev_key:
            rank = i + 1
            prev_key = r["key"]
        out.append({"rank": rank, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    unranked.sort(key=lambda r: r["player"])
    for r in unranked:
        out.append({"rank": None, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out
