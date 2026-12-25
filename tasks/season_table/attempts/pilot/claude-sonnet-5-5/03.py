def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pt(i):  # i is 1-based place
        return pts[i - 1] if 1 <= i <= len(pts) else 0

    players = {}
    for ev in events:
        day = ev["day"]
        res = ev.get("results", [])
        groups = {}
        for r in res:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r["player"])
        for r in res:
            name = r["player"]
            if r["place"] is None:
                players.setdefault(name, []).append((day, 0, True, None))
        for p, names in groups.items():
            n = len(names)
            total = sum(pt(q) for q in range(p, p + n))
            v = total // n
            if day <= half:
                v = (v + 1) // 2
            for name in names:
                players.setdefault(name, []).append((day, v, False, p))

    rows = []
    for name, rs in players.items():
        dq = [r for r in rs if r[2]]
        non = [r for r in rs if not r[2]]
        slots = max(0, best - len(dq))
        # sort by points desc, day desc
        non_sorted = sorted(non, key=lambda r: (r[1], r[0]), reverse=True)
        kept = non_sorted[:slots]
        dropped = non_sorted[slots:]
        points = sum(r[1] for r in kept)
        firsts = sum(1 for r in kept if r[3] == 1)
        total_all = sum(r[1] for r in rs)
        rows.append({
            "player": name,
            "points": points,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
            "key": (-points, -firsts, -total_all),
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (r["key"], r["player"]))
    out = []
    prev_key = None
    rank = 0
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
