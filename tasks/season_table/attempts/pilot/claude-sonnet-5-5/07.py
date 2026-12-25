def solve(data):
    points = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pt(i):
        return points[i - 1] if 1 <= i <= len(points) else 0

    players = {}  # name -> list of (day, points, is_dq, place)
    for ev in data["events"]:
        day = ev["day"]
        res = ev["results"]
        counts = {}
        for r in res:
            if r["place"] is not None:
                counts[r["place"]] = counts.get(r["place"], 0) + 1
        for r in res:
            name = r["player"]
            p = r["place"]
            if p is None:
                players.setdefault(name, []).append((day, 0, True, None))
            else:
                k = counts[p]
                s = sum(pt(i) for i in range(p, p + k)) // k
                if day <= half:
                    s = (s + 1) // 2
                players.setdefault(name, []).append((day, s, False, p))

    rows = []
    for name, rs in players.items():
        dq = [r for r in rs if r[2]]
        others = [r for r in rs if not r[2]]
        slots = max(0, best - len(dq))
        others.sort(key=lambda r: (r[1], r[0]), reverse=True)
        kept = others[:slots]
        dropped = others[slots:]
        total_pts = sum(r[1] for r in kept)
        firsts = sum(1 for r in kept if r[3] == 1)
        alltotal = sum(r[1] for r in rs)
        rows.append({
            "player": name,
            "points": total_pts,
            "firsts": firsts,
            "total": alltotal,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total"], r["player"]))
    unranked.sort(key=lambda r: r["player"])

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
    for r in unranked:
        out.append({"rank": None, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out
