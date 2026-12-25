def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    def pt(place):
        return pts[place - 1] if 1 <= place <= len(pts) else 0

    players = {}  # name -> list of (day, points, place, dq)
    for ev in events:
        day = ev["day"]
        res = ev["results"]
        groups = {}
        for r in res:
            players.setdefault(r["player"], [])
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r["player"])
        for r in res:
            if r["place"] is None:
                players[r["player"]].append((day, 0, None, True))
        for p, names in groups.items():
            k = len(names)
            total = sum(pt(p + i) for i in range(k))
            v = total // k
            if day <= half:
                v = (v + 1) // 2
            for n in names:
                players[n].append((day, v, p, False))

    rows = []
    for name, rs in players.items():
        if not rs:
            continue
        d = sum(1 for r in rs if r[3])
        slots = max(0, best - d)
        non = [r for r in rs if not r[3]]
        non.sort(key=lambda r: (-r[1], _neg(r[0])))
        counted = non[:slots]
        dropped = non[slots:]
        points = sum(r[1] for r in counted)
        firsts = sum(1 for r in counted if r[2] == 1)
        total = sum(r[1] for r in rs)
        rows.append({
            "player": name,
            "points": points,
            "firsts": firsts,
            "total": total,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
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


def _neg(day):
    # key making later days sort first
    return tuple(-ord(c) for c in day)
