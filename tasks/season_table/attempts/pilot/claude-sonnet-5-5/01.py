def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pp(i):
        return pts[i - 1] if 1 <= i <= len(pts) else 0

    players = {}  # name -> list of (day, points, is_dq, place)
    for ev in events:
        day = ev["day"]
        res = ev["results"]
        groups = {}
        for r in res:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r["player"])
        for r in res:
            players.setdefault(r["player"], [])
        for p, names in groups.items():
            k = len(names)
            total = sum(pp(i) for i in range(p, p + k))
            val = total // k
            if day <= half:
                val = (val + 1) // 2
            for n in names:
                players[n].append((day, val, False, p))
        for r in res:
            if r["place"] is None:
                players[r["player"]].append((day, 0, True, None))

    rows = []
    for name, rs in players.items():
        if not rs:
            continue
        dqs = [r for r in rs if r[2]]
        others = [r for r in rs if not r[2]]
        slots = max(0, best - len(dqs))
        # sort by points desc, later day first
        order = sorted(others, key=lambda r: (r[1], r[0]), reverse=True)
        kept = order[:slots]
        dropped = order[slots:]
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
    prev = None
    rank = 0
    for i, r in enumerate(ranked):
        if r["key"] != prev:
            rank = i + 1
            prev = r["key"]
        out.append({"rank": rank, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    unranked.sort(key=lambda r: r["player"])
    for r in unranked:
        out.append({"rank": None, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out
