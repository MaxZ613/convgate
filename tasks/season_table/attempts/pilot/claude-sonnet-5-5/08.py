def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pp(i):  # points for 1-based place i
        return pts[i - 1] if 1 <= i <= len(pts) else 0

    players = {}  # name -> list of (day, points, is_dq, is_first)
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
                players.setdefault(name, []).append((day, 0, True, False))
                continue
            k = counts[p]
            total = sum(pp(i) for i in range(p, p + k))
            v = total // k
            if day <= half:
                v = (v + 1) // 2
            players.setdefault(name, []).append((day, v, False, p == 1))

    rows = []
    for name, rs in players.items():
        dq = [r for r in rs if r[2]]
        others = [r for r in rs if not r[2]]
        slots = max(0, best - len(dq))
        others.sort(key=lambda r: (r[1], r[0]), reverse=True)
        kept = others[:slots]
        dropped = others[slots:]
        points = sum(r[1] for r in kept)
        firsts = sum(1 for r in kept if r[3])
        total = sum(r[1] for r in rs)
        rows.append({
            "name": name,
            "points": points,
            "firsts": firsts,
            "total": total,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total"], r["name"]))
    out = []
    prev = None
    rank = 0
    for i, r in enumerate(ranked):
        key = (r["points"], r["firsts"], r["total"])
        if key != prev:
            rank = i + 1
            prev = key
        out.append({"rank": rank, "player": r["name"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    unranked.sort(key=lambda r: r["name"])
    for r in unranked:
        out.append({"rank": None, "player": r["name"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out
